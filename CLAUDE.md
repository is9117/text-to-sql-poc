# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**t2sql** is a proof-of-concept CLI application that translates natural language questions into SQL queries using an agentic approach with OpenAI's language models. The system uses a **single, comprehensive system prompt** that embeds the entire database schema and business context at startup—there is no RAG, no schema slicing, no dynamic retrieval.

## Development Setup

This project uses **uv** as the package manager. Python 3.12 is required (pinned in `.python-version`).

```bash
# Initial setup
uv sync              # Creates venv, installs all dependencies

# Create environment file
make setup-env       # Copies .env.example to .env

# Run the application
make run             # Uses uv run python -m t2sql
```

## Key Commands

### Package Management
```bash
make add PKG=package-name       # Add production dependency
make add-dev PKG=pytest         # Add dev dependency
make remove PKG=package-name    # Remove dependency
make lock                       # Update uv.lock after manual changes
make sync                       # Sync dependencies from lock file
```

### Running & Testing
```bash
make run                        # Run the CLI application
make test                       # Run tests (pytest)
make format                     # Format with black
make lint                       # Lint with ruff
make check                      # Run format + lint
```

### Utilities
```bash
make logs                       # View recent session logs
make logs-tail                  # Tail latest log file
make db-check                   # Check database connection
make info                       # Show project information
make clean                      # Remove venv and cache files
```

## Architecture

### Core Data Flow

1. **System Prompt Construction** (`system_prompt.py`)
   - At startup, loads all files from `t2sql/context/`:
     - `business_background.md` - Domain knowledge
     - `persona.md` - Agent behavior guidelines
     - `guardrails.md` - Safety rules and constraints
     - `ddl.sql` - Complete PostgreSQL schema (CREATE TABLE statements)
     - `meanings.yaml` - Table/column descriptions and relationships
     - `examples.md` - High-quality NL→SQL example pairs
   - Assembles these into a single, large system prompt
   - **Cached on module load** - system prompt is built once and reused

2. **Agent Loop** (`agent.py`)
   - Maintains multi-turn conversation history (max 10 turns by default)
   - Uses OpenAI function calling with the `execute_sql` tool
   - Implements **retry logic**: max 1 repair attempt per query failure
   - History management: keeps recent turns to control context window size

3. **SQL Execution** (`tools.py`)
   - Connects to PostgreSQL via psycopg
   - Automatically enforces LIMIT clause (default: 1000 rows)
   - Sets query timeout (default: 60 seconds)
   - **Error classification**: ParserError, SchemaError, TypeError, PermissionError, Timeout, RuntimeError
   - Returns structured JSON: `{ok: bool, columns: [...], rows_preview: [...], row_count: int}` or `{ok: bool, error_message: str, error_class: str}`

4. **CLI Interface** (`t2sql_cli.py`)
   - Plain-text TUI (no colors, no fancy formatting)
   - Commands: `:help`, `:exit`, `:quit`, `:history`
   - User input is **never echoed to stdout** (privacy requirement)
   - All interactions logged to `logs/session-YYYYMMDD-HHMMSS.log`

### Component Relationships

```
t2sql_cli.py (entry point)
    │
    ├─→ Agent (agent.py)
    │     ├─→ get_system_prompt() (system_prompt.py)
    │     │     └─→ loads context/* files
    │     ├─→ OpenAI API (chat.completions.create with tools)
    │     └─→ execute_sql() (tools.py)
    │           └─→ psycopg → PostgreSQL
    │
    └─→ Config (config.py)
          └─→ Environment variables (.env)
```

## Critical Constraints

### System Prompt Philosophy
- **No RAG, no retrieval**: The entire schema fits in the system prompt
- **No schema slicing**: All tables/columns are always available
- **Single system prompt per session**: Built once at startup, cached globally
- This approach only works if the schema is small enough to fit in the LLM's context window

### Retry Policy
- **Max 1 retry per query**: After a failed query, the agent attempts one repair
- If repair fails, the agent asks the user for clarification
- This prevents infinite loops and excessive API calls

### Logging Requirements
- User input is logged to file but **never echoed to stdout**
- All tool calls (SQL queries) are logged with parameters
- Tool results are logged (row counts or error details)
- Use INFO for high-level events, DEBUG for payloads

### Error Handling
The `classify_error()` function in `tools.py` maps database errors to semantic categories:
- **ParserError**: SQL syntax errors
- **SchemaError**: Table/column doesn't exist
- **TypeError**: Type mismatches, cast failures
- **PermissionError**: Access denied
- **Timeout**: Query exceeded time limit
- **RuntimeError**: All other errors

The agent uses these error classes to decide repair strategies.

## Customization Workflows

### Adapting to a New Database Schema

1. **Update DDL**: Edit `t2sql/context/ddl.sql` with CREATE TABLE statements
2. **Update Meanings**: Edit `t2sql/context/meanings.yaml`:
   ```yaml
   tables:
     your_table:
       description: "Brief purpose"
       columns:
         column_name: "What this column represents"
   relationships:
     - "table1.id → table2.foreign_key (description)"
   ```
3. **Add Examples**: Edit `t2sql/context/examples.md` with NL→SQL pairs
4. **Optionally customize**:
   - `business_background.md` - Domain-specific knowledge
   - `persona.md` - Agent communication style
   - `guardrails.md` - Safety rules specific to your data

After changes, restart the application (system prompt is cached, so it won't reload until restart).

### Supporting a Different Database (e.g., MySQL)

Currently hardcoded to PostgreSQL. To add MySQL support:

1. Edit `t2sql/tools.py`:
   - Replace `psycopg` with `mysql.connector` (or add conditional logic)
   - Update `config.get_db_connection_string()` format
   - Adjust SQL dialect in examples (e.g., MySQL uses backticks, no `date_trunc`)

2. Update `t2sql/context/ddl.sql` with MySQL-compatible DDL

3. Update `pyproject.toml` dependencies:
   ```bash
   make remove PKG=psycopg
   make add PKG=mysql-connector-python
   ```

### Using a Different LLM

The system supports any OpenAI-compatible API via environment variables:

```bash
# Local LLM server (e.g., Ollama, vLLM)
OPENAI_BASE_URL=http://localhost:8000/v1
LLM_MODEL=mistral-7b-instruct

# Azure OpenAI
OPENAI_BASE_URL=https://your-resource.openai.azure.com/
LLM_MODEL=gpt-4
```

No code changes required—`agent.py` uses the OpenAI SDK with configurable base_url.

## Environment Configuration

Required environment variables (in `.env`):
```bash
# OpenAI
OPENAI_API_KEY=sk-...              # Required
OPENAI_BASE_URL=https://...        # Optional, defaults to OpenAI
LLM_MODEL=gpt-4o-mini              # Optional, defaults to gpt-4o-mini

# Database
DB_HOST=localhost                  # Required
DB_PORT=5432                       # Required
DB_NAME=your_db                    # Required
DB_USER=user                       # Required
DB_PASSWORD=password               # Required

# Logging
LOG_DIR=./logs                     # Optional, defaults to ./logs
```

The application will **fail fast** if required variables are missing (`config.py` exits with clear error messages).

## Testing & Debugging

### Manual Testing
```bash
# Run the CLI
make run

# Example interaction:
t2sql> What are the top 5 products by revenue?
# Agent will generate SQL, execute it, and return results
```

### Log Analysis
```bash
# View recent logs
make logs

# Tail latest log in real-time
make logs-tail

# Logs contain:
# - User input (verbatim)
# - LLM API calls and responses
# - SQL queries executed
# - Query results or errors
```

### Database Connection Testing
```bash
# Verify database config is correct
make db-check
```

## Important Implementation Notes

### Why psycopg (not psycopg2)?
- `psycopg` (v3+) is the modern, actively maintained version
- Better performance and async support (though we use sync API)
- Binary distribution via `psycopg[binary]` for easy installation

### Why hatchling (not setuptools)?
- Better uv compatibility
- Simpler, more modern build backend
- Faster builds

### Message History Management
The agent keeps the last ~30 messages (10 turns × 3 messages/turn average) to balance:
- **Context retention**: Multi-turn follow-ups work correctly
- **Token efficiency**: Prevents context window overflow
- **Cost control**: Limits API costs

This is configurable via `Agent(max_history_turns=N)`.

### Tool Call Format
The `EXECUTE_SQL_TOOL` in `tools.py` defines the OpenAI function schema:
- Tool name: `execute_sql`
- Required parameter: `sql` (string)
- Optional parameters: `row_limit` (int, default 1000), `timeout_ms` (int, default 60000)

The agent receives structured JSON responses that guide repair attempts.

## Current Limitations

- **Single-process**: No multi-user support
- **No streaming**: Responses are not streamed
- **No query caching**: Each query executes fresh
- **No cost tracking**: No budgets or usage monitoring
- **Schema size limit**: Full schema must fit in LLM context window
- **PostgreSQL only**: Hardcoded to PostgreSQL (though extensible)

These are intentional for the PoC scope.
