"""Celery background worker task for long-running analytical queries (pending worker queue config)."""
from app.worker.celery_app import celery_app


@celery_app.task(name="querycraft.execute_async_query")
def execute_async_query_task(execution_id: str) -> dict:
    return {"execution_id": execution_id, "status": "queued_worker_stub"}
