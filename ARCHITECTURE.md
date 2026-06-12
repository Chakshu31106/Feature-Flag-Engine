# Architecture Decision Record

## ADR-001: FastAPI over Flask
- FastAPI generates an OpenAPI spec automatically (`/docs`, `/openapi.json`)
- Pydantic v2 integration means request validation is schema-first
- Async support is built-in (needed for WebSocket in Day 3)

## ADR-002: Raw sqlite3 over SQLAlchemy / Tortoise
- No migration framework needed for a two-table schema
- `sqlite3.Row` gives dict-like access without an ORM overhead
- The database file is a single portable artifact — easy to reset, backup, or inspect

## ADR-003: Dataclasses for DB models, Pydantic for API schemas
- DB models (`models.py`) are plain dataclasses with `from_row()` factory methods
- API schemas (`schemas.py`) are Pydantic models with validation logic
- Keeps the DB layer dependency-free and testable in isolation

## ADR-004: Percentage rollout via deterministic hash (Day 4)
- `hash(flag_id + user_id) % 100` ensures the same user always lands in the same bucket
- No external storage needed — fully stateless evaluation

## Component Diagram (ASCII)

```
┌─────────────────────────────────────────────┐
│              FastAPI Backend                │
│                                             │
│  /health   /flags   /configs   /ws/flags   │
│      │         │        │           │      │
│  HealthRouter FlagsRouter ConfigsRouter WS  │
│              │        │                    │
│         ┌───▼────────▼────┐               │
│         │  SQLite (raw)   │               │
│         │  feature_flags  │               │
│         │  remote_configs │               │
│         └────────────────┘               │
└─────────────────────────────────────────────┘
         ▲                    ▲
         │  REST              │  WebSocket / SSE
┌────────┴───────┐   ┌───────┴──────────────┐
│  Textual TUI   │   │  Flutter Client SDK  │
│   (Day 5)      │   │     (Day 6–7)        │
└────────────────┘   └──────────────────────┘
```