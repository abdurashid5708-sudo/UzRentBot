.PHONY: install dev install-dev lint typecheck test test-cov migrate makemigrations run-bot run-api run-celery docker-up docker-down

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

lint:
	ruff check src/ tests/

lint-fix:
	ruff check --fix src/ tests/

typecheck:
	mypy src/

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=src --cov-report=term --cov-report=html

migrate:
	alembic upgrade head

makemigrations:
	alembic revision --autogenerate -m "$(name)"

run-bot:
	python -m src.main bot

run-api:
	python -m src.main api

run-celery:
	celery -A src.core.celery_app worker --loglevel=info

run-all:
	python -m src.main all

docker-up:
	docker compose -f docker/docker-compose.yml up -d

docker-down:
	docker compose -f docker/docker-compose.yml down

seed:
	python scripts/seed_data.py

backup:
	python scripts/backup_db.py

restore:
	python scripts/restore_db.py
