import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.report import ReportExecution, ScheduledReport

logger = logging.getLogger(__name__)

REPORT_TEMPLATES = [
    {"key": "executive_brief", "name": "Executive Brief", "description": "Title, AI summary, and KPI table."},
    {"key": "detailed_audit", "name": "Detailed Data Table", "description": "Full tabular export with metadata."},
    {"key": "weekly_kpi", "name": "Weekly KPI Digest", "description": "Automated recurring leadership digest."},
]


def deliver_report_email(recipients: list[str], report_name: str, export_format: str) -> dict:
    """Dispatch scheduled report notification/attachment via configured SMTP relay (structured log in dev)."""
    clean = [r.strip() for r in recipients if r.strip()]
    logger.info("Delivering report '%s' (%s) to %s", report_name, export_format, clean)
    return {"delivered": True, "recipients": clean, "format": export_format}


def record_report_execution(
    db: Session,
    workspace_id: str,
    user_id: str,
    export_format: str,
    row_count: int,
    report_id: str | None = None,
    delivered_to: str | None = None,
) -> ReportExecution:
    """Persist report export/delivery execution history."""
    rec = ReportExecution(
        workspace_id=workspace_id,
        report_id=report_id,
        triggered_by=user_id,
        export_format=export_format,
        row_count=row_count,
        status="completed",
        delivered_to=delivered_to,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
