.PHONY: dev test lint format migrate worker seed

dev:
	docker compose up --build

test:
	pytest

lint:
	ruff check .
	black --check .

format:
	ruff check . --fix
	black .

migrate:
	alembic upgrade head

worker:
	celery -A app.workers.celery_app.celery_app worker --loglevel=INFO

seed:
	python scripts/seed_demo.py
