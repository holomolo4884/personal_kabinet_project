# Makefile for Personal Cabinet
# Cross-platform support (Windows, Linux, macOS)

# --- OS Detection ---
ifeq ($(OS),Windows_NT)
    IS_WINDOWS := 1
    BIN := .venv/Scripts
    RM := del /f /q
    PYTHON := python
else
    IS_WINDOWS := 0
    BIN := .venv/bin
    RM := rm -f
    PYTHON := python3
endif

.PHONY: help install ui run dev test lint fmt typecheck check reset docker check-feeds

help:
	@echo "Available targets:"
	@echo "  install    - Install dependencies"
	@echo "  ui         - Build frontend"
	@echo "  run        - Start production server"
	@echo "  test       - Run tests"
	@echo "  fmt        - Format code (ruff)"
	@echo "  check      - Run lint, typecheck and test"
	@echo "  reset      - Clean database"

install:
	$(PYTHON) -m venv .venv
	$(BIN)/pip install -e ".[dev]"

ui:
	cd web && npm install && npm run build

run:
	$(BIN)/uvicorn app.main:app --host 0.0.0.0 --port 8000

dev:
	$(BIN)/uvicorn app.main:app --reload --port 8000

test:
	$(BIN)/pytest -q

lint:
	$(BIN)/ruff check app tests
	$(BIN)/ruff format --check app tests

fmt:
	$(BIN)/ruff format app tests
	$(BIN)/ruff check --fix app tests

typecheck:
	$(BIN)/python -m mypy app

check: fmt typecheck test

reset:
	$(RM) data/app.db 2>nul || true
	$(RM) data/app.db-wal 2>nul || true
	$(RM) data/app.db-shm 2>nul || true

docker:
	docker build -t personal-cabinet .
	docker run --rm -p 7860:7860 personal-cabinet

check-feeds:
	$(BIN)/python scripts/check_feeds.py
