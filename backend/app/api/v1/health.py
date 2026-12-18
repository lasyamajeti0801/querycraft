from datetime import datetime, timezone
from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def health_check() -> dict:
    """Return basic service health status."""
    settings = get_settings()
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/live")
def liveness_probe() -> dict:
    """Kubernetes liveness probe endpoint."""
    return {"status": "alive"}


@router.get("/ready")
def readiness_probe() -> dict:
    """Readiness probe reporting dependency status."""
    return {"status": "ready", "checks": {"api": "ok"}}
