.PHONY: dev migrate seed test lint tui help

help:
	@echo ""
	@echo "  make dev      Start FastAPI dev server (hot reload)"
	@echo "  make tui      Start the Textual TUI (server must be running)"
	@echo "  make migrate  Create database tables"
	@echo "  make seed     Seed database with demo data"
	@echo "  make test     Run pytest"
	@echo "  make lint     Run ruff linter"
	@echo ""

dev:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

tui:
	cd backend && PYTHONPATH=. python -m tui.app

migrate:
	cd backend && python -m scripts.migrate

seed:
	cd backend && python -m scripts.seed

test:
	cd backend && pytest tests/ -v --cov=app --cov-report=term-missing

lint:
	cd backend && ruff check app/ scripts/ tui/