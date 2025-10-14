"""SQL execution tool for PostgreSQL.

Handles query execution, error classification, and result formatting.
"""
import logging
import re
from typing import Any, Dict, List
import psycopg
from psycopg import sql

from .config import config

logger = logging.getLogger(__name__)


class SQLExecutionError(Exception):
    """Base class for SQL execution errors."""

    pass


def classify_error(error: Exception) -> str:
    """Classify a database error into a category.

    Args:
        error: The exception raised during query execution

    Returns:
        Error class string: ParserError, SchemaError, TypeError, PermissionError, Timeout, RuntimeError
    """
    error_msg = str(error).lower()

    # Parser errors
    if "syntax error" in error_msg or "parse error" in error_msg:
        return "ParserError"

    # Schema errors
    if (
        "does not exist" in error_msg
        or "relation" in error_msg
        or "column" in error_msg
        or "table" in error_msg
    ):
        return "SchemaError"

    # Type errors
    if (
        "type" in error_msg
        or "cast" in error_msg
        or "cannot" in error_msg
        or "incompatible" in error_msg
    ):
        return "TypeError"

    # Permission errors
    if "permission" in error_msg or "denied" in error_msg or "not authorized" in error_msg:
        return "PermissionError"

    # Timeout errors
    if "timeout" in error_msg or "time limit" in error_msg or "canceled" in error_msg:
        return "Timeout"

    # Default to RuntimeError
    return "RuntimeError"


def ensure_limit(sql_query: str, row_limit: int = 1000) -> str:
    """Ensure a LIMIT clause exists in the query.

    Args:
        sql_query: The SQL query to check
        row_limit: Maximum rows to return

    Returns:
        SQL query with LIMIT clause
    """
    # Simple check: if LIMIT is already present, return as-is
    if re.search(r"\bLIMIT\b", sql_query, re.IGNORECASE):
        return sql_query

    # Otherwise, append LIMIT
    sql_query = sql_query.rstrip().rstrip(";")
    return f"{sql_query}\nLIMIT {row_limit};"


def execute_sql(
    sql_query: str, row_limit: int = 1000, timeout_ms: int = 60000
) -> Dict[str, Any]:
    """Execute a SQL query against PostgreSQL.

    Args:
        sql_query: The SQL query to execute
        row_limit: Maximum number of rows to return
        timeout_ms: Query timeout in milliseconds

    Returns:
        Dictionary with execution results:
        - On success: {"ok": True, "columns": [...], "rows_preview": [...], "row_count": N}
        - On failure: {"ok": False, "error_message": "...", "error_class": "..."}
    """
    # Ensure LIMIT is present
    sql_query = ensure_limit(sql_query, row_limit)

    logger.info(f"Executing SQL query (timeout={timeout_ms}ms)")
    logger.debug(f"Query: {sql_query}")

    conn = None
    try:
        # Connect to the database
        conn = psycopg.connect(
            config.get_db_connection_string(), options=f"-c statement_timeout={timeout_ms}"
        )

        # Execute query
        with conn.cursor() as cur:
            cur.execute(sql_query)

            # Check if this is a SELECT query that returns rows
            if cur.description:
                # Get column names
                columns = [desc[0] for desc in cur.description]

                # Fetch rows
                rows = cur.fetchall()
                row_count = len(rows)

                # Convert rows to list of lists for JSON serialization
                rows_preview = [list(row) for row in rows]

                logger.info(f"Query succeeded: {row_count} rows returned")

                return {
                    "ok": True,
                    "columns": columns,
                    "rows_preview": rows_preview,
                    "row_count": row_count,
                }
            else:
                # Non-SELECT query (INSERT, UPDATE, DELETE, etc.)
                affected_rows = cur.rowcount
                logger.info(f"Query succeeded: {affected_rows} rows affected")

                return {
                    "ok": True,
                    "columns": [],
                    "rows_preview": [],
                    "row_count": affected_rows,
                }

    except psycopg.Error as e:
        error_class = classify_error(e)
        error_message = str(e).split("\n")[0]  # Get first line of error

        logger.warning(f"Query failed: {error_class} - {error_message}")
        logger.debug(f"Full error: {e}")

        return {"ok": False, "error_message": error_message, "error_class": error_class}

    except Exception as e:
        error_class = "RuntimeError"
        error_message = str(e)

        logger.error(f"Unexpected error: {error_message}")
        logger.debug(f"Full error: {e}", exc_info=True)

        return {"ok": False, "error_message": error_message, "error_class": error_class}

    finally:
        if conn:
            conn.close()


# Tool definition for OpenAI function calling
EXECUTE_SQL_TOOL = {
    "type": "function",
    "function": {
        "name": "execute_sql",
        "description": "Execute a SQL query against the PostgreSQL database and return results",
        "parameters": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "The SQL query to execute",
                },
                "row_limit": {
                    "type": "integer",
                    "description": "Maximum number of rows to return (default: 1000)",
                    "default": 1000,
                },
                "timeout_ms": {
                    "type": "integer",
                    "description": "Query timeout in milliseconds (default: 60000)",
                    "default": 60000,
                },
            },
            "required": ["sql"],
        },
    },
}
