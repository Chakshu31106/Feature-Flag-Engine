## Day 2 — CRUD API Layer
**Status:** ✅ Complete

### What was built
- Full CRUD for /flags: list, create, get, toggle, update-rule, delete
- Full CRUD for /configs: list, create, get, update, delete
- 409 Conflict on duplicate name/key
- 404 on all missing resource operations
- Pydantic v2 validation: slug names, percentage range, group requires value
- 35 pytest tests — all passing, ~87% coverage
- OpenAPI spec exported to /openapi.json

### Design decisions
- /flags/evaluate declared before /{flag_id} to avoid route shadowing
- Toggle is a PATCH not PUT — it's a state flip, not a full replacement
- Timestamps use SQLite datetime('now') — no Python datetime dependency