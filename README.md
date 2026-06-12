# Feature Flag & Config Engine

A self-hosted, lightweight feature flag and remote configuration engine.
DIY alternative to LaunchDarkly and Firebase Remote Config.

## Stack
| Layer | Technology |
|---|---|
| Backend API | Python · FastAPI · SQLite |
| Terminal UI | Textual (Day 5) |
| Client SDK | Flutter / Dart (Day 6–7) |
| Real-time | WebSockets + SSE (Day 3) |

## Quick Start

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m scripts.migrate
python -m scripts.seed
uvicorn app.main:app --reload
```

API docs → http://localhost:8000/docs  
Health   → http://localhost:8000/health

## Project Status
See [PROGRESS.md](./PROGRESS.md) for daily updates.