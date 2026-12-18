from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AIUsageLog


def record_ai_usage(
    db: Session,
    workspace_id: str,
    user_id: str,
    provider: str,
    model_name: str,
    tokens_used: int,
    latency_ms: float = 0.0,
    status: str = "success",
) -> AIUsageLog:
    """Persist AI request and token consumption telemetry."""
    rec = AIUsageLog(
        workspace_id=workspace_id,
        user_id=user_id,
        provider=provider,
        model_name=model_name,
        tokens_used=tokens_used,
        latency_ms=latency_ms,
        status=status,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def summarize_ai_usage(db: Session, workspace_id: str | None = None) -> dict:
    """Aggregate total AI requests and token consumption."""
    stmt = select(
        func.count(AIUsageLog.id),
        func.coalesce(func.sum(AIUsageLog.tokens_used), 0),
    )
    if workspace_id:
        stmt = stmt.where(AIUsageLog.workspace_id == workspace_id)
    total_requests, total_tokens = db.execute(stmt).one()
    return {"total_requests": int(total_requests or 0), "total_tokens": int(total_tokens or 0)}
