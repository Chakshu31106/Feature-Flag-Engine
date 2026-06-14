import asyncio
from typing import List

from fastapi import APIRouter, HTTPException, status

from app.broker import broker
from app.database import get_connection
from app.models import FeatureFlag
from app.schemas import (
    FlagCreate,
    FlagResponse,
    FlagUpdateRule,
    MessageResponse,
)

router = APIRouter(prefix="/flags", tags=["flags"])



@router.get("/evaluate", response_model=MessageResponse)
def evaluate_flags():
    """[STUB — Day 4] Evaluate flags for a specific user context."""
    return MessageResponse(message="GET /flags/evaluate → implemented Day 4")


@router.get("/", response_model=List[FlagResponse])
def list_flags():
    """Return every feature flag ordered by creation time."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM feature_flags ORDER BY created_at DESC"
        ).fetchall()
    return [FeatureFlag.from_row(r).__dict__ for r in rows]


@router.post("/", response_model=FlagResponse, status_code=status.HTTP_201_CREATED)
def create_flag(payload: FlagCreate):
    """Create a new feature flag. Name must be a unique lowercase slug."""
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM feature_flags WHERE name = ?", (payload.name,)
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Flag '{payload.name}' already exists.",
            )
        cursor = conn.execute(
            "INSERT INTO feature_flags (name, enabled, rule_type, rule_value) "
            "VALUES (?, ?, ?, ?)",
            (payload.name, int(payload.enabled), payload.rule_type, payload.rule_value),
        )
        row = conn.execute(
            "SELECT * FROM feature_flags WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return FeatureFlag.from_row(row).__dict__


@router.get("/{flag_id}", response_model=FlagResponse)
def get_flag(flag_id: int):
    """Fetch a single flag by its integer id."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM feature_flags WHERE id = ?", (flag_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id} not found.")
    return FeatureFlag.from_row(row).__dict__


@router.patch("/{flag_id}/toggle", response_model=FlagResponse)
async def toggle_flag(flag_id: int):
    """
    Flip a flag's enabled state (ON → OFF, OFF → ON).
    Broadcasts a delta event to every connected WebSocket/SSE client.
    """
    def _db_toggle():
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM feature_flags WHERE id = ?", (flag_id,)
            ).fetchone()
            if not row:
                return None
            new_state = not bool(row["enabled"])
            conn.execute(
                "UPDATE feature_flags "
                "SET enabled = ?, updated_at = datetime('now') WHERE id = ?",
                (int(new_state), flag_id),
            )
            return conn.execute(
                "SELECT * FROM feature_flags WHERE id = ?", (flag_id,)
            ).fetchone()

    row = await asyncio.to_thread(_db_toggle)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id} not found.")

    flag = FeatureFlag.from_row(row)

    # ── Real-time broadcast ───────────────────────────────────────
    await broker.publish({
        "type": "flag_toggled",
        "id": flag.id,
        "name": flag.name,
        "enabled": flag.enabled,
        "rule_type": flag.rule_type,
        "rule_value": flag.rule_value,
    })

    return flag.__dict__


@router.put("/{flag_id}/rule", response_model=FlagResponse)
async def update_rule(flag_id: int, payload: FlagUpdateRule):
    """
    Updating the targeting rule for a flag.
    Broadcasts a delta event to every connected client.
    """
    def _db_update():
        with get_connection() as conn:
            if not conn.execute(
                "SELECT id FROM feature_flags WHERE id = ?", (flag_id,)
            ).fetchone():
                return None
            conn.execute(
                "UPDATE feature_flags "
                "SET rule_type = ?, rule_value = ?, updated_at = datetime('now') "
                "WHERE id = ?",
                (payload.rule_type, payload.rule_value, flag_id),
            )
            return conn.execute(
                "SELECT * FROM feature_flags WHERE id = ?", (flag_id,)
            ).fetchone()

    row = await asyncio.to_thread(_db_update)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id} not found.")

    flag = FeatureFlag.from_row(row)

    # ── Real-time broadcast ───────────────────────────────────────
    await broker.publish({
        "type": "rule_updated",
        "id": flag.id,
        "name": flag.name,
        "enabled": flag.enabled,
        "rule_type": flag.rule_type,
        "rule_value": flag.rule_value,
    })

    return flag.__dict__


@router.delete("/{flag_id}", response_model=MessageResponse)
def delete_flag(flag_id: int):
    """Permanently delete a flag."""
    with get_connection() as conn:
        if not conn.execute(
            "SELECT id FROM feature_flags WHERE id = ?", (flag_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Flag {flag_id} not found.")
        conn.execute("DELETE FROM feature_flags WHERE id = ?", (flag_id,))
    return MessageResponse(message=f"Flag {flag_id} deleted successfully.")