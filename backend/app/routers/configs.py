from typing import List

from fastapi import APIRouter, HTTPException, status

from app.database import get_connection
from app.models import RemoteConfig
from app.schemas import (
    ConfigCreate,
    ConfigResponse,
    ConfigUpdate,
    MessageResponse,
)

router = APIRouter(prefix="/configs", tags=["configs"])


@router.get("/", response_model=List[ConfigResponse])
def list_configs():
    """Return all remote config variables ordered by creation time."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM remote_configs ORDER BY created_at DESC"
        ).fetchall()
    return [RemoteConfig.from_row(r).__dict__ for r in rows]


@router.post("/", response_model=ConfigResponse, status_code=status.HTTP_201_CREATED)
def create_config(payload: ConfigCreate):
    """Create a new config variable."""
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM remote_configs WHERE key = ?", (payload.key,)
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Config '{payload.key}' already exists.",
            )
        cursor = conn.execute(
            """
            INSERT INTO remote_configs (key, value, value_type)
            VALUES (?, ?, ?)
            """,
            (payload.key, payload.value, payload.value_type),
        )
        row = conn.execute(
            "SELECT * FROM remote_configs WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return RemoteConfig.from_row(row).__dict__


@router.get("/{key}", response_model=ConfigResponse)
def get_config(key: str):
    """Fetch a single config variable by its key."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM remote_configs WHERE key = ?", (key,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Config '{key}' not found.")
    return RemoteConfig.from_row(row).__dict__


@router.put("/{key}", response_model=ConfigResponse)
def update_config(key: str, payload: ConfigUpdate):
    """Update the value and/or type of a config variable."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM remote_configs WHERE key = ?", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Config '{key}' not found.")
        conn.execute(
            """
            UPDATE remote_configs
            SET value = ?, value_type = ?, updated_at = datetime('now')
            WHERE key = ?
            """,
            (payload.value, payload.value_type, key),
        )
        row = conn.execute(
            "SELECT * FROM remote_configs WHERE key = ?", (key,)
        ).fetchone()
    return RemoteConfig.from_row(row).__dict__


@router.delete("/{key}", response_model=MessageResponse)
def delete_config(key: str):
    """Permanently delete a config variable."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM remote_configs WHERE key = ?", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Config '{key}' not found.")
        conn.execute("DELETE FROM remote_configs WHERE key = ?", (key,))
    return MessageResponse(message=f"Config '{key}' deleted successfully.")