# Makefile for agent-template

.PHONY: help install dev lint format test coverage type-check security-check check ci clean run

# Default target
help:
	@echo "Available commands:"
	@echo "  make install         - Install dependencies (production)"
	@echo "  make dev             - Install dependencies (development)"
	@echo "  make lint            - Run linter (ruff check)"
	@echo "  make format          - Format code (ruff format)"
	@echo "  make test            - Run tests"
	@echo "  make coverage        - Run tests with coverage"
	@echo "  make type-check      - Type checking (mypy)"
	@echo "  make security-check  - Security check (bandit)"
	@echo "  make check           - Run all checks (lint + type + security + test)"
	@echo "  make ci              - CI pipeline (format + all checks)"
	@echo "  make clean           - Clean cache and artifacts"
	@echo "  make run             - Run application"

# Install dependencies
install:
	uv sync --no-dev

dev:
	uv sync --extra dev
	uv run pre-commit install

# Linting and formatting
lint:
	uv run ruff check app tests

format:
	uv run ruff format app tests
	uv run ruff check --fix app tests

# Testing
test:
	uv run pytest

coverage:
	uv run pytest --cov=app --cov-report=html --cov-report=term-missing

# Type checking
type-check:
	uv run mypy app --ignore-missing-imports

# Security check
security-check:
	uv run bandit -r app -c pyproject.toml

# Full check (without formatting)
check: lint type-check security-check test

# CI pipeline (format + all checks + coverage)
ci: format lint type-check security-check coverage

# Clean
clean:
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf .ruff_cache
	rm -rf htmlcov
	rm -rf .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Run application
run:
	uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
