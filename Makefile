.PHONY: dev migrate seed test lint help

help:
	@echo ""
	@echo "  make dev      Start FastAPI dev server (hot reload)"
	@echo "  make migrate  Create database tables"
	@echo "  make seed     Seed database with demo data"
	@echo "  make test     Run pytest"
	@echo "  make lint     Run ruff linter"
	@echo ""

dev:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

migrate:
	cd backend && python -m scripts.migrate

seed:
	cd backend && python -m scripts.seed

test:
	cd backend && pytest tests/ -v

lint:
	cd backend && ruff check app/ scripts/

tui:
	cd backend && PYTHONPATH=. python -m tui.app