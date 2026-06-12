"""
Feature Flags router — stubbed for Day 1.
Full implementation: Day 2 (CRUD) + Day 3 (real-time toggle broadcast).
"""
from fastapi import APIRouter
from app.schemas import MessageResponse

router = APIRouter(prefix="/flags", tags=["flags"])


@router.get("/", response_model=MessageResponse)
def list_flags():
    """[STUB — Day 2] List all feature flags."""
    return MessageResponse(message="GET /flags → implemented Day 2")


@router.post("/", response_model=MessageResponse, status_code=201)
def create_flag():
    """[STUB — Day 2] Create a new feature flag."""
    return MessageResponse(message="POST /flags → implemented Day 2")


@router.patch("/{flag_id}/toggle", response_model=MessageResponse)
def toggle_flag(flag_id: int):
    """[STUB — Day 2+3] Toggle a flag on/off and broadcast via WebSocket."""
    return MessageResponse(message=f"PATCH /flags/{flag_id}/toggle → implemented Day 2")


@router.put("/{flag_id}/rule", response_model=MessageResponse)
def update_rule(flag_id: int):
    """[STUB — Day 2] Update targeting rule for a flag."""
    return MessageResponse(message=f"PUT /flags/{flag_id}/rule → implemented Day 2")


@router.delete("/{flag_id}", response_model=MessageResponse)
def delete_flag(flag_id: int):
    """[STUB — Day 2] Delete a flag."""
    return MessageResponse(message=f"DELETE /flags/{flag_id} → implemented Day 2")


@router.get("/evaluate", response_model=MessageResponse)
def evaluate_flags():
    """[STUB — Day 4] Evaluate flags for a specific user context."""
    return MessageResponse(message="GET /flags/evaluate → implemented Day 4")