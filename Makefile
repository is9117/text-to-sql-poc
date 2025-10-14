.PHONY: help install dev sync clean run test format lint check venv

# Default target
help:
	@echo "t2sql - Text-to-SQL PoC CLI"
	@echo ""
	@echo "Available targets:"
	@echo "  help       - Show this help message"
	@echo ""
	@echo "UV Package Manager Commands:"
	@echo "  install    - Install dependencies using uv"
	@echo "  dev        - Install package in development mode"
	@echo "  sync       - Sync dependencies (creates venv if needed)"
	@echo "  venv       - Create virtual environment"
	@echo "  clean      - Remove virtual environment and cached files"
	@echo "  update     - Update dependencies to latest versions"
	@echo ""
	@echo "T2SQL Application Commands:"
	@echo "  run        - Run the t2sql CLI"
	@echo "  test       - Run tests (if available)"
	@echo "  format     - Format code with black"
	@echo "  lint       - Lint code with ruff"
	@echo "  check      - Run all checks (format + lint)"
	@echo ""
	@echo "Setup Commands:"
	@echo "  setup      - Full setup: venv + install + dev"
	@echo "  setup-env  - Create .env file from template"

# =============================================================================
# UV Package Manager Commands
# =============================================================================

install:
	@echo "Installing dependencies with uv..."
	uv pip install -r requirements.txt

dev:
	@echo "Installing package in development mode..."
	uv pip install -e .

sync:
	@echo "Syncing dependencies (creates venv if needed)..."
	uv sync

venv:
	@echo "Creating virtual environment with Python 3.12..."
	uv venv

clean:
	@echo "Cleaning up..."
	rm -rf .venv
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	@echo "Clean complete!"

update:
	@echo "Updating dependencies..."
	uv pip compile requirements.txt --upgrade
	uv pip install -r requirements.txt

# =============================================================================
# T2SQL Application Commands
# =============================================================================

run:
	@echo "Starting t2sql CLI..."
	python -m t2sql

run-direct:
	@echo "Running t2sql directly..."
	python t2sql/t2sql_cli.py

test:
	@echo "Running tests..."
	@if [ -d "tests" ]; then \
		python -m pytest tests/ -v; \
	else \
		echo "No tests directory found. Skipping tests."; \
	fi

format:
	@echo "Formatting code with black..."
	@if uv pip list | grep -q black; then \
		python -m black t2sql/; \
	else \
		echo "black not installed. Install with: uv pip install black"; \
	fi

lint:
	@echo "Linting code with ruff..."
	@if uv pip list | grep -q ruff; then \
		python -m ruff check t2sql/; \
	else \
		echo "ruff not installed. Install with: uv pip install ruff"; \
	fi

check: format lint
	@echo "All checks complete!"

# =============================================================================
# Setup Commands
# =============================================================================

setup: venv install dev
	@echo ""
	@echo "Setup complete!"
	@echo "Activate the virtual environment with:"
	@echo "  source .venv/bin/activate"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Create .env file (run 'make setup-env' or copy .env.example)"
	@echo "  2. Configure database and API keys in .env"
	@echo "  3. Run the application with 'make run'"

setup-env:
	@if [ ! -f .env ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo ".env file created! Please edit it with your credentials."; \
	else \
		echo ".env file already exists. Skipping."; \
	fi

# =============================================================================
# Development Commands
# =============================================================================

logs:
	@echo "Recent session logs:"
	@ls -lt logs/ | head -n 6

logs-tail:
	@echo "Tailing latest log file..."
	@tail -f `ls -t logs/*.log | head -n 1`

logs-clean:
	@echo "Cleaning old log files (keeping last 10)..."
	@ls -t logs/*.log | tail -n +11 | xargs rm -f
	@echo "Log cleanup complete!"

# =============================================================================
# Database Commands (optional helpers)
# =============================================================================

db-check:
	@echo "Checking database connection..."
	@python -c "from t2sql.config import config; print(f'DB: {config.db_host}:{config.db_port}/{config.db_name}')"

# =============================================================================
# Info Commands
# =============================================================================

info:
	@echo "Project Information:"
	@echo "  Python version: $$(python --version)"
	@echo "  UV version: $$(uv --version 2>/dev/null || echo 'not installed')"
	@echo "  Virtual env: $$(if [ -d .venv ]; then echo 'exists'; else echo 'not created'; fi)"
	@echo "  .env file: $$(if [ -f .env ]; then echo 'exists'; else echo 'not found'; fi)"
	@echo ""
	@echo "Installed packages:"
	@if [ -d .venv ]; then uv pip list; else echo "Virtual environment not created"; fi
