.PHONY: install ui run dev test lint fmt typecheck check reset docker

install:
	python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"

ui:
	cd web && if [ -f package-lock.json ]; then npm ci; else npm install; fi && npm run build

run:
	. .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port $${LC_PORT:-8000}

dev:
	. .venv/bin/activate && uvicorn app.main:app --reload --port 8000

test:
	. .venv/bin/activate && LC_NEWS_MODE=snapshot pytest -q

lint:
	. .venv/bin/activate && ruff check app tests && ruff format --check app tests

fmt:
	. .venv/bin/activate && ruff format app tests && ruff check --fix app tests

typecheck:
	. .venv/bin/activate && mypy app

check: lint typecheck test

reset:
	rm -f data/app.db data/app.db-wal data/app.db-shm

docker:
	docker build -t personal-cabinet . && docker run --rm -p 7860:7860 personal-cabinet

check-feeds:
	. .venv/bin/activate && python scripts/check_feeds.py