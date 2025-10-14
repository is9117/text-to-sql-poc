"""System prompt builder.

Loads context files and constructs a comprehensive system prompt for the agent.
"""
from pathlib import Path
import yaml


def load_context_file(filename: str) -> str:
    """Load a context file from the context directory.

    Args:
        filename: Name of the file to load

    Returns:
        File contents as a string
    """
    context_dir = Path(__file__).parent / "context"
    file_path = context_dir / filename

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return f"[Error: {filename} not found]"
    except Exception as e:
        return f"[Error loading {filename}: {e}]"


def load_meanings_yaml() -> str:
    """Load and format the meanings.yaml file.

    Returns:
        Formatted YAML content as a string
    """
    context_dir = Path(__file__).parent / "context"
    file_path = context_dir / "meanings.yaml"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        # Return pretty-printed YAML
        return yaml.dump(data, default_flow_style=False, allow_unicode=True)
    except Exception as e:
        return f"[Error loading meanings.yaml: {e}]"


def build_system_prompt() -> str:
    """Build the complete system prompt from context files.

    Returns:
        Complete system prompt as a string
    """
    business_background = load_context_file("business_background.md")
    persona = load_context_file("persona.md")
    guardrails = load_context_file("guardrails.md")
    ddl = load_context_file("ddl.sql")
    meanings = load_meanings_yaml()
    examples = load_context_file("examples.md")

    system_prompt = f"""ROLE
You translate business questions into valid, efficient PostgreSQL SQL and return concise answers.

BUSINESS BACKGROUND
{business_background}

AGENT PERSONA
{persona}

GUARDRAILS
{guardrails}

SCHEMA & DDL
{ddl}

TABLE/COLUMN MEANINGS & RELATIONSHIPS
{meanings}

EXAMPLES
{examples}

INTERACTION PROTOCOL
1) Plan briefly which tables/columns and joins you'll use.
2) Produce a single SQL statement.
3) The host runtime will execute it and return (ok/data or error).
4) If error: repair once, else ask a single clarifying question.
5) When successful: summarize the result succinctly and offer the SQL.

OUTPUT FORMAT
- "Plan:" one short line.
- "SQL:" fenced code block with SQL.
- After tool result:
  - If ok: "Answer:" + short text. If rows present, show a small textual preview (no tables/markdown needed).
  - If error: "RepairPlan:" one line and produce a revised SQL, or ask 1 clarifying question.
"""

    return system_prompt


# Cache the system prompt on module load
_system_prompt_cache = None


def get_system_prompt() -> str:
    """Get the cached system prompt, building it if necessary.

    Returns:
        System prompt as a string
    """
    global _system_prompt_cache
    if _system_prompt_cache is None:
        _system_prompt_cache = build_system_prompt()
    return _system_prompt_cache
