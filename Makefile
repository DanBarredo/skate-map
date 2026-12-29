.PHONY: dev check test migrate seed format lint typecheck

BACKEND_DIR := backend

dev:
	docker compose up -d database
	cd $(BACKEND_DIR) && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

lint:
	cd $(BACKEND_DIR) && uv run ruff check app tests migrations
	cd $(BACKEND_DIR) && uv run ruff format --check app tests migrations

format:
	cd $(BACKEND_DIR) && uv run ruff check --fix app tests migrations
	cd $(BACKEND_DIR) && uv run ruff format app tests migrations

typecheck:
	cd $(BACKEND_DIR) && uv run mypy app

test:
	cd $(BACKEND_DIR) && uv run pytest

check: lint typecheck
	cd $(BACKEND_DIR) && uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=80

migrate:
	cd $(BACKEND_DIR) && uv run alembic -c migrations/alembic.ini upgrade head

seed:
	cd $(BACKEND_DIR) && uv run python -m app.scripts.seed
