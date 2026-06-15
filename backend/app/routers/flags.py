import asyncio
from typing import List

from fastapi import APIRouter, HTTPException, Query, status

from app.broker import broker
from app.database import get_connection
from app.evaluator import evaluate_all
from app.models import FeatureFlag
from app.schemas import (
    EvaluationResponse,
    FlagCreate,
    FlagResponse,
    FlagUpdateRule,
    MessageResponse,
)

router = APIRouter(prefix="/flags", tags=["flags"])


# /evaluate MUST be declared before /{flag_id} to avoid FastAPI
# treating the literal word "evaluate" as an integer path param.
@router.get("/evaluate", response_model=EvaluationResponse)
def evaluate_flags(
    user_id: str = Query(..., description="Unique user identifier"),
    groups: str = Query(
        default="",
        description="Comma-separated group names this user belongs to",
        examples=["beta,internal"],
    ),
):
    """
    Evaluate all feature flags for a specific user context.

    Returns the full flag list with `enabled_for_user` showing whether
    each flag is active for this user given their id and group membership.

    Examples:
        GET /flags/evaluate?user_id=alice
        GET /flags/evaluate?user_id=alice&groups=beta,internal
    """
    user_groups = [g.strip() for g in groups.split(",") if g.strip()]

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, enabled, rule_type, rule_value "
            "FROM feature_flags ORDER BY id"
        ).fetchall()

    flags_raw = [dict(r) for r in rows]
    evaluated = evaluate_all(flags_raw, user_id=user_id, user_groups=user_groups)

    return EvaluationResponse(
        user_id=user_id,
        groups=user_groups,
        flags=evaluated,
        total=len(evaluated),
        active=sum(1 for f in evaluated if f["enabled_for_user"]),
    )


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
    Update the targeting rule for a flag.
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