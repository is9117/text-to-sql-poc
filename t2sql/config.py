"""Configuration management for t2sql.

Loads and validates environment variables required for the application.
"""
import os
import sys
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional


class Config:
    """Application configuration from environment variables."""

    def __init__(self):
        """Initialize configuration and validate required variables."""
        # OpenAI Configuration
        self.openai_api_key: str = self._get_required("OPENAI_API_KEY")
        self.openai_base_url: Optional[str] = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

        # Database Configuration
        self.db_host: str = self._get_required("DB_HOST")
        self.db_port: int = int(os.getenv("DB_PORT", "5432"))
        self.db_name: str = self._get_required("DB_NAME")
        self.db_user: str = self._get_required("DB_USER")
        self.db_password: str = self._get_required("DB_PASSWORD")

        # Logging Configuration
        self.log_dir: Path = Path(os.getenv("LOG_DIR", "./logs"))
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Miscellaneous
        self.max_retry: int = os.getenv("MAX_RETRY", 1)

    @staticmethod
    def _get_required(key: str) -> str:
        """Get a required environment variable or exit with error.

        Args:
            key: Environment variable name

        Returns:
            The environment variable value

        Raises:
            SystemExit: If the variable is not set
        """
        value = os.getenv(key)
        if not value:
            print(f"ERROR: Required environment variable {key} is not set.", file=sys.stderr)
            print("Please check your .env file or environment configuration.", file=sys.stderr)
            sys.exit(1)
        return value

    def get_db_connection_string(self) -> str:
        """Build PostgreSQL connection string.

        Returns:
            PostgreSQL connection string
        """
        return (
            f"host={self.db_host} "
            f"port={self.db_port} "
            f"dbname={self.db_name} "
            f"user={self.db_user} "
            f"password={self.db_password}"
        )


# Global config instance
config = Config()
