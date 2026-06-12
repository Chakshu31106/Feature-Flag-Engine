"""
Remote Configs router — stubbed for Day 1.
Full implementation: Day 2.
"""
from fastapi import APIRouter
from app.schemas import MessageResponse

router = APIRouter(prefix="/configs", tags=["configs"])


@router.get("/", response_model=MessageResponse)
def list_configs():
    """[STUB — Day 2] List all remote config variables."""
    return MessageResponse(message="GET /configs → implemented Day 2")


@router.post("/", response_model=MessageResponse, status_code=201)
def create_config():
    """[STUB — Day 2] Create a new config variable."""
    return MessageResponse(message="POST /configs → implemented Day 2")


@router.put("/{key}", response_model=MessageResponse)
def update_config(key: str):
    """[STUB — Day 2] Update a config variable's value."""
    return MessageResponse(message=f"PUT /configs/{key} → implemented Day 2")


@router.delete("/{key}", response_model=MessageResponse)
def delete_config(key: str):
    """[STUB — Day 2] Delete a config variable."""
    return MessageResponse(message=f"DELETE /configs/{key} → implemented Day 2")