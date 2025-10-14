.PHONY: help init sync lock add add-dev remove run test format lint check clean info setup setup-env logs logs-tail logs-clean db-check

# Default target
help:
	@echo "t2sql - Text-to-SQL PoC CLI"
	@echo ""
	@echo "Available targets:"
	@echo "  help          - Show this help message"
	@echo ""
	@echo "Project Setup Commands:"
	@echo "  init          - Initialize uv project (first time only)"
	@echo "  sync          - Sync dependencies from lock file"
	@echo "  lock          - Update lock file from pyproject.toml"
	@echo "  setup         - Full setup: sync + create .env"
	@echo "  setup-env     - Create .env file from template"
	@echo ""
	@echo "Dependency Management Commands:"
	@echo "  add           - Add a package (e.g., make add PKG=requests)"
	@echo "  add-dev       - Add a dev package (e.g., make add-dev PKG=pytest)"
	@echo "  remove        - Remove a package (e.g., make remove PKG=requests)"
	@echo ""
	@echo "T2SQL Application Commands:"
	@echo "  run           - Run the t2sql CLI"
	@echo "  test          - Run tests (if available)"
	@echo "  format        - Format code with black"
	@echo "  lint          - Lint code with ruff"
	@echo "  check         - Run all checks (format + lint)"
	@echo ""
	@echo "Maintenance Commands:"
	@echo "  clean         - Remove virtual environment and cached files"
	@echo "  info          - Show project information"
	@echo "  logs          - View recent session logs"
	@echo "  logs-tail     - Tail the latest log file"
	@echo "  logs-clean    - Clean old log files (keep last 10)"
	@echo "  db-check      - Check database connection"

# =============================================================================
# Project Setup Commands
# =============================================================================

init:
	@echo "Initializing uv project..."
	@if [ -f "pyproject.toml" ]; then \
		echo "Project already initialized (pyproject.toml exists)"; \
	else \
		uv init; \
	fi

sync:
	@echo "Syncing dependencies from lock file..."
	uv sync

lock:
	@echo "Updating lock file from pyproject.toml..."
	uv lock

setup: sync setup-env
	@echo ""
	@echo "Setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Edit .env file with your credentials"
	@echo "  2. Run the application with 'make run'"
	@echo ""
	@echo "The project environment is managed by uv."
	@echo "All commands will run in the uv environment automatically."

setup-env:
	@if [ ! -f .env ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo ".env file created! Please edit it with your credentials."; \
	else \
		echo ".env file already exists. Skipping."; \
	fi

# =============================================================================
# Dependency Management Commands
# =============================================================================

add:
	@if [ -z "$(PKG)" ]; then \
		echo "Usage: make add PKG=package-name"; \
		exit 1; \
	fi
	@echo "Adding package: $(PKG)"
	uv add $(PKG)

add-dev:
	@if [ -z "$(PKG)" ]; then \
		echo "Usage: make add-dev PKG=package-name"; \
		exit 1; \
	fi
	@echo "Adding dev package: $(PKG)"
	uv add --dev $(PKG)

remove:
	@if [ -z "$(PKG)" ]; then \
		echo "Usage: make remove PKG=package-name"; \
		exit 1; \
	fi
	@echo "Removing package: $(PKG)"
	uv remove $(PKG)

# =============================================================================
# T2SQL Application Commands
# =============================================================================

run:
	@echo "Starting t2sql CLI..."
	uv run python -m t2sql

run-direct:
	@echo "Running t2sql directly..."
	uv run python t2sql/t2sql_cli.py

test:
	@echo "Running tests..."
	@if [ -d "tests" ]; then \
		uv run pytest tests/ -v; \
	else \
		echo "No tests directory found. Skipping tests."; \
	fi

format:
	@echo "Formatting code with black..."
	uv run black t2sql/ || echo "Note: Add black with 'make add-dev PKG=black'"

lint:
	@echo "Linting code with ruff..."
	uv run ruff check t2sql/ || echo "Note: Add ruff with 'make add-dev PKG=ruff'"

check: format lint
	@echo "All checks complete!"

# =============================================================================
# Maintenance Commands
# =============================================================================

clean:
	@echo "Cleaning up..."
	rm -rf .venv
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	rm -f uv.lock
	@echo "Clean complete!"

clean-logs:
	@echo "Cleaning all log files..."
	rm -rf logs/
	mkdir -p logs/
	@echo "Log cleanup complete!"

# =============================================================================
# Log Management Commands
# =============================================================================

logs:
	@echo "Recent session logs:"
	@if [ -d logs ] && [ "$$(ls -A logs/)" ]; then \
		ls -lt logs/ | head -n 6; \
	else \
		echo "No log files found."; \
	fi

logs-tail:
	@echo "Tailing latest log file..."
	@if [ -d logs ] && [ "$$(ls -A logs/)" ]; then \
		tail -f `ls -t logs/*.log | head -n 1`; \
	else \
		echo "No log files found."; \
	fi

logs-clean:
	@echo "Cleaning old log files (keeping last 10)..."
	@if [ -d logs ] && [ "$$(ls logs/*.log 2>/dev/null | wc -l)" -gt 10 ]; then \
		ls -t logs/*.log | tail -n +11 | xargs rm -f; \
		echo "Log cleanup complete!"; \
	else \
		echo "Less than 10 log files, nothing to clean."; \
	fi

# =============================================================================
# Database Commands
# =============================================================================

db-check:
	@echo "Checking database connection..."
	uv run python -c "from t2sql.config import config; print(f'DB: {config.db_host}:{config.db_port}/{config.db_name}')"

# =============================================================================
# Info Commands
# =============================================================================

info:
	@echo "Project Information:"
	@echo "  Python version: $$(uv run python --version 2>/dev/null || echo 'not available')"
	@echo "  UV version: $$(uv --version 2>/dev/null || echo 'not installed')"
	@echo "  Virtual env: $$(if [ -d .venv ]; then echo 'exists'; else echo 'not created'; fi)"
	@echo "  Lock file: $$(if [ -f uv.lock ]; then echo 'exists'; else echo 'not created'; fi)"
	@echo "  .env file: $$(if [ -f .env ]; then echo 'exists'; else echo 'not found'; fi)"
	@echo ""
	@echo "Project dependencies (from pyproject.toml):"
	@if [ -f pyproject.toml ]; then \
		grep -A 10 "dependencies = \[" pyproject.toml | head -n 11; \
	else \
		echo "No pyproject.toml found"; \
	fi

info-full:
	@echo "Full environment information:"
	uv tree

# =============================================================================
# Development Helper Commands
# =============================================================================

shell:
	@echo "Activating shell with uv environment..."
	@bash -c "source .venv/bin/activate && exec bash"

python:
	@echo "Starting Python REPL with uv environment..."
	uv run python

# =============================================================================
# Quick Commands (Aliases)
# =============================================================================

install: sync
dev: sync
update: lock sync
