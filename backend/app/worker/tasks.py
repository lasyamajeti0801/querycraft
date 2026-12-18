from app.worker.celery_app import celery_app


@celery_app.task(name="querycraft.health_ping")
def health_ping() -> dict:
    """Simple Celery worker heartbeat task."""
    return {"status": "ok", "worker": "querycraft"}
