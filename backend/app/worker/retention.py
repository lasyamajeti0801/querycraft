"""Automated data retention and audit log archival Celery task (pending compliance policy)."""
from app.worker.celery_app import celery_app


@celery_app.task(name="querycraft.archive_old_audit_logs")
def archive_old_audit_logs(retention_days: int = 365) -> dict:
    return {"retention_days": retention_days, "archived": 0}
