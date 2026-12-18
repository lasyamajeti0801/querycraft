"""Scheduled Celery beat task for periodic data source health monitoring (pending review)."""
from app.worker.celery_app import celery_app


@celery_app.task(name="querycraft.check_all_datasources_health")
def check_all_datasources_health() -> dict:
    return {"checked": 0, "status": "scheduled_stub"}
