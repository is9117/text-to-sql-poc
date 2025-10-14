"""Text-to-SQL CLI application.

Plain-text TUI for interacting with the text-to-SQL agent.
"""
import sys
import logging
from datetime import datetime
from pathlib import Path

from .config import config
from .agent import Agent


def setup_logging() -> Path:
    """Set up file logging for the session.

    Returns:
        Path to the log file
    """
    # Create log file with timestamp
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file = config.log_dir / f"session-{timestamp}.log"

    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )

    # Set DEBUG level for detailed logs
    logging.getLogger("t2sql").setLevel(logging.DEBUG)

    return log_file


def print_welcome(log_file: Path):
    """Print welcome message.

    Args:
        log_file: Path to the session log file
    """
    print("t2sql - Text-to-SQL PoC CLI")
    print(f"Session log: {log_file}")
    print("Type :help for commands, :exit to quit")
    print()


def print_help():
    """Print help message."""
    print("Commands:")
    print("  :help     - Show this help message")
    print("  :exit     - Exit the application")
    print("  :quit     - Exit the application")
    print("  :history  - Show conversation history count")
    print()
    print("Usage:")
    print("  Enter your business question in natural language.")
    print("  The agent will translate it to SQL and execute it.")
    print()


def main():
    """Main CLI loop."""
    logger = logging.getLogger(__name__)

    # Set up logging
    try:
        log_file = setup_logging()
    except Exception as e:
        print(f"ERROR: Failed to set up logging: {e}", file=sys.stderr)
        sys.exit(1)

    logger.info("=== t2sql CLI session started ===")

    # Print welcome message
    print_welcome(log_file)

    # Initialize agent
    try:
        agent = Agent()
    except Exception as e:
        logger.error(f"Failed to initialize agent: {e}", exc_info=True)
        print(f"ERROR: Failed to initialize agent: {e}", file=sys.stderr)
        print("Please check your environment configuration and database connection.", file=sys.stderr)
        sys.exit(1)

    # Main loop
    while True:
        # Print prompt (no newline)
        print("t2sql> ", end="", flush=True)

        # Read user input
        try:
            user_input = input()
        except EOFError:
            # Handle Ctrl+D
            print()
            logger.info("EOF received, exiting")
            break
        except KeyboardInterrupt:
            # Handle Ctrl+C
            print()
            logger.info("Keyboard interrupt, exiting")
            break

        # Log user input (but don't echo to stdout)
        logger.info(f"User input: {user_input}")

        # Check for empty input
        if not user_input.strip():
            continue

        # Handle commands
        if user_input.strip() in (":exit", ":quit"):
            logger.info("Exit command received")
            break

        elif user_input.strip() == ":help":
            print_help()
            continue

        elif user_input.strip() == ":history":
            count = agent.get_history_count()
            print(f"Conversation history: {count} messages")
            print()
            continue

        # Process user input with agent
        try:
            response = agent.process_user_input(user_input)
            print(response)
            print()  # Extra newline for readability
        except Exception as e:
            logger.error(f"Error processing input: {e}", exc_info=True)
            print(f"ERROR: {e}", file=sys.stderr)
            print()

    # Cleanup
    print("Goodbye!")
    logger.info("=== t2sql CLI session ended ===")


if __name__ == "__main__":
    main()
