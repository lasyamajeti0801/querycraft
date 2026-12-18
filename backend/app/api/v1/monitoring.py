from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rbac import require_roles
from app.core.redis import get_redis_client
from app.db.session import get_db
from app.models.query_execution import QueryExecution
from app.models.security import SecurityAuditLog
from app.models.user import User

router = APIRouter(prefix="/monitoring", tags=["Monitoring & Diagnostics"])

API_QUERIES_COUNTER = Counter("querycraft_queries_total", "Total executed analytical queries")


@router.get("/health")
def system_health(
    _admin: User = Depends(require_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Inspect database, cache, and query engine operational health."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    cache_ok = False
    try:
        cache_ok = bool(get_redis_client().ping())
    except Exception:
        cache_ok = False

    total_queries = int(db.scalar(select(func.count(QueryExecution.id))) or 0)
    blocked_events = int(db.scalar(select(func.count(SecurityAuditLog.id))) or 0)

    settings = get_settings()
    return {
        "status": "healthy" if db_ok else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": {
            "metadata_db": "up" if db_ok else "down",
            "cache": "up" if cache_ok else "fallback",
        },
        "metrics": {
            "total_queries_executed": total_queries,
            "security_events_logged": blocked_events,
            "rate_limit_rpm": settings.rate_limit_requests_per_minute,
        },
    }


@router.get("/metrics")
def prometheus_metrics():
    """Expose Prometheus-compatible text metrics."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
