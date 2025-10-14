"""Agent loop with OpenAI integration.

Handles multi-turn conversations, tool calling, and retry logic.
"""
import json
import logging
from typing import Dict, List, Any, Optional
from openai import OpenAI

from .config import config
from .system_prompt import get_system_prompt
from .tools import execute_sql, EXECUTE_SQL_TOOL

logger = logging.getLogger(__name__)


class Agent:
    """Text-to-SQL agent with multi-turn conversation support."""

    def __init__(self, max_history_turns: int = 10):
        """Initialize the agent.

        Args:
            max_history_turns: Maximum number of conversation turns to keep in context
        """
        self.client = OpenAI(api_key=config.openai_api_key, base_url=config.openai_base_url)
        self.model = config.llm_model
        self.system_prompt = get_system_prompt()
        self.history: List[Dict[str, Any]] = []
        self.max_history_turns = max_history_turns
        self.max_retry = config.max_retry

        logger.info(f"Agent initialized with model: {self.model}")
        logger.debug(f"System prompt length: {len(self.system_prompt)} chars")

    def _build_messages(self) -> List[Dict[str, Any]]:
        """Build the message list for the API call.

        Returns:
            List of messages including system prompt and recent history
        """
        messages = [{"role": "system", "content": self.system_prompt}]

        # Add recent history (keep last N turns to control context size)
        recent_history = self.history[-(self.max_history_turns * 3):]  # 3 messages per turn avg
        messages.extend(recent_history)

        return messages

    def _call_tool(self, tool_name: str, tool_args: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool and return the result.

        Args:
            tool_name: Name of the tool to call
            tool_args: Arguments for the tool

        Returns:
            Tool execution result
        """
        logger.info(f"Calling tool: {tool_name}")
        logger.debug(f"Tool arguments: {json.dumps(tool_args, indent=2)}")

        if tool_name == "execute_sql":
            result = execute_sql(
                sql_query=tool_args["sql"],
                row_limit=tool_args.get("row_limit", 1000),
                timeout_ms=tool_args.get("timeout_ms", 60000),
            )
            logger.debug(f"Tool result: {json.dumps(result, indent=2)}")
            return result
        else:
            logger.error(f"Unknown tool: {tool_name}")
            return {
                "ok": False,
                "error_message": f"Unknown tool: {tool_name}",
                "error_class": "RuntimeError",
            }

    def process_user_input(self, user_input: str) -> str:
        """Process a user input and return the agent's response.

        Args:
            user_input: User's question or input

        Returns:
            Agent's text response to display to the user
        """
        logger.info("Processing user input")
        logger.debug(f"User input: {user_input}")

        # Add user message to history
        self.history.append({"role": "user", "content": user_input})

        # Track retries (max 1 per turn)
        retry_count = 0
        max_retries = self.max_retry

        while retry_count <= max_retries:
            # Build messages and call OpenAI
            messages = self._build_messages()

            logger.debug(f"Calling OpenAI API (attempt {retry_count + 1})")

            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=messages, tools=[EXECUTE_SQL_TOOL], temperature=0
                )
            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                return f"Error communicating with LLM: {e}"

            message = response.choices[0].message
            finish_reason = response.choices[0].finish_reason

            logger.debug(f"Finish reason: {finish_reason}")

            # If the model wants to call a tool
            if finish_reason == "tool_calls" and message.tool_calls:
                tool_call = message.tool_calls[0]
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                # Add assistant's tool call to history
                self.history.append(
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": tool_call.id,
                                "type": "function",
                                "function": {"name": tool_name, "arguments": tool_call.function.arguments},
                            }
                        ],
                    }
                )

                # Execute the tool
                tool_result = self._call_tool(tool_name, tool_args)

                # Add tool result to history
                self.history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(tool_result),
                    }
                )

                # If the query succeeded, get the final answer
                if tool_result.get("ok"):
                    logger.info("Query succeeded, getting final answer")
                    retry_count = max_retries + 1  # Exit loop after next response
                else:
                    # Query failed, allow one retry
                    logger.warning(f"Query failed on attempt {retry_count + 1}")
                    retry_count += 1

                    if retry_count > max_retries:
                        logger.info("Max retries reached, getting final response")
                        retry_count = max_retries + 1  # Exit loop after next response

            else:
                # Model responded with text (either a question or final answer)
                response_text = message.content or ""

                # Add assistant response to history
                self.history.append({"role": "assistant", "content": response_text})

                logger.info("Agent response ready")
                logger.debug(f"Response: {response_text}")

                return response_text

        # Fallback (should not reach here)
        return "Error: Unexpected agent state"

    def reset_history(self):
        """Clear the conversation history."""
        self.history = []
        logger.info("Conversation history reset")

    def get_history_count(self) -> int:
        """Get the number of messages in history.

        Returns:
            Number of messages in history
        """
        return len(self.history)
