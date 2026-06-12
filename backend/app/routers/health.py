from fastapi import APIRouter, HTTPException

from app.config import APP_NAME, APP_VERSION
from app.database import get_connection
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
def health_check():
    """
    Returns server status and basic DB stats.
    Use this as the liveness probe in Docker / k8s.
    """
    try:
        with get_connection() as conn:
            flags_count = conn.execute(
                "SELECT COUNT(*) FROM feature_flags"
            ).fetchone()[0]
            configs_count = conn.execute(
                "SELECT COUNT(*) FROM remote_configs"
            ).fetchone()[0]
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unreachable: {exc}")

    return HealthResponse(
        status="ok",
        app=APP_NAME,
        version=APP_VERSION,
        flags_count=flags_count,
        configs_count=configs_count,
    )