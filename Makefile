# Makefile for Personal Cabinet
# Cross-platform (Windows / Linux / macOS)
# - Detection of OS done via 'if exist' test at recipe runtime
# - Python: python3 on Unix, python on Windows
# - Venv activation: .venv\Scripts\activate.bat (Win) / . .venv/bin/activate (Unix)

.PHONY: help install ui run dev test lint fmt typecheck check reset docker check-feeds

# --- Python ---
# Try python3 first (Unix), fall back to python (Windows)
PYTHON ?= python3

# Helper to get the right activate command for the current OS
# We'll use 'if exist' test inside each recipe shell block

# --- Targets ---

help:
	@echo "Targets:"
	@echo "  install    - Create venv and install dependencies"
	@echo "  ui         - Build UI (npm install + build)"
	@echo "  run        - Start server (port 8000)"
	@echo "  dev        - Start server with reload"
	@echo "  test       - Run pytest (offline snapshot mode)"
	@echo "  lint       - Run ruff check + format check"
	@echo "  fmt        - Run ruff format + fix"
	@echo "  typecheck  - Run mypy type checker"
	@echo "  check      - Run lint + typecheck + test"
	@echo "  reset    - Remove database files"
	@echo "  docker     - Build and run Docker container"
	@echo "  check-feeds- Run feed check script"

install:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% -m pip install -e ".[dev]"
		) else (
			@. .venv/bin/activate && %PYTHON% -m pip install -e ".[dev]"
		)

ui:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@cd web && npm install && npm run build
		) else (
			@cd web && npm install && npm run build
		)

run:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% -m uvicorn app.main:app --host 0.0.0.0 --port $$(LC_PORT:-8000)
		) else (
			@. .venv/bin/activate && %PYTHON% -m uvicorn app.main:app --host 0.0.0.0 --port $$(LC_PORT:-8000)
		)

dev:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% -m uvicorn app.main:app --reload --port 8000
		) else (
			@. .venv/bin/activate && %PYTHON% -m uvicorn app.main:app --reload --port 8000
		)

test:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && LC_NEWS_MODE=snapshot %PYTHON% -m pytest -q
		) else (
			@. .venv/bin/activate && LC_NEWS_MODE=snapshot %PYTHON% -m pytest -q
		)

lint:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% check app tests && %PYTHON% format --check app tests
		) else (
			@. .venv/bin/activate && %PYTHON% check app tests && %PYTHON% format --check app tests
		)

fmt:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% format app tests && %PYTHON% check --fix app tests
		) else (
			@. .venv/bin/activate && %PYTHON% format app tests && %PYTHON% check --fix app tests
		)

typecheck:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% mypy app
		) else (
			@. .venv/bin/activate && %PYTHON% mypy app
		)

check: lint typecheck test

reset:
	@if exist data\app.db del /f data\app.db
	@if exist data\app.db-wal del /f data\app.db-wal
	@if exist data\app.db-shm del /f data\app.db-shm

docker:
	docker build -t personal-cabinet . && docker run --rm -p 7860:7860 personal-cabinet

check-feeds:
	@rem --- Windows path ---
	@if exist .venv\Scripts\activate.bat (
			@call .venv\Scripts\activate.bat && %PYTHON% scripts/check_feeds.py
		) else (
			@. .venv/bin/activate && %PYTHON% scripts/check_feeds.py
		)