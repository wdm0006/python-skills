# Makefile Reference

## Standard Makefile

```makefile
.PHONY: help dev test lint format typecheck clean build

help:
	@echo "Commands: dev test lint format typecheck clean build"

dev:
	uv sync --extra dev
	uv run pre-commit install

test:
	uv run pytest

lint:
	uv run ruff check src tests
	uv run ruff format --check src tests

format:
	uv run ruff check --fix src tests
	uv run ruff format src tests

typecheck:
	uv run mypy src tests

clean:
	rm -rf build dist .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov

build: clean
	uv build
```

## Additional Targets

```makefile
# Documentation
docs:
	uv run --extra docs sphinx-build -W -b html docs docs/_build/html

docs-serve:
	uv run python -m http.server --directory docs/_build/html

# Coverage report
coverage:
	uv run pytest --cov-report=html
	open htmlcov/index.html

# Security scanning
security:
	uvx bandit -r src/
	uvx pip-audit .
```
