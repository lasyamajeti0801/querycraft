from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rbac import has_permission
from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.report import ReportExecution, ScheduledReport
from app.services.export_service import (
    export_csv_bytes,
    export_excel_bytes,
    export_json_bytes,
    export_pdf_bytes,
)
from app.services.report_scheduler import (
    REPORT_TEMPLATES,
    deliver_report_email,
    record_report_execution,
)

router = APIRouter(prefix="/reports", tags=["Reporting & Exports"])


class ExportRequest(BaseModel):
    title: str = "QueryCraft Export"
    export_format: str = Field(pattern="^(csv|json|excel|pdf)$")
    columns: list[str]
    rows: list[dict[str, Any]]
    summary: str = ""


class ScheduledReportCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    datasource_id: Optional[str] = None
    sql_text: str = Field(min_length=1)
    export_format: str = Field(default="pdf", pattern="^(csv|json|excel|pdf)$")
    template_name: str = "executive_brief"
    cron_expression: str = "0 8 * * 1"
    recipients: list[str] = []


@router.get("/templates")
def list_report_templates(_tenant: TenantContext = Depends(get_tenant_context)):
    """List available report formatting templates."""
    return REPORT_TEMPLATES


@router.post("/export")
def export_data(
    payload: ExportRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Export query results to CSV, JSON, Excel, or PDF with RBAC export permission check."""
    if not has_permission(tenant.role, "reports:export"):
        raise HTTPException(status_code=403, detail=f"Role '{tenant.role}' is not permitted to export reports")

    fmt = payload.export_format.lower()
    if fmt == "csv":
        data = export_csv_bytes(payload.columns, payload.rows)
        media = "text/csv"
        ext = "csv"
    elif fmt == "json":
        data = export_json_bytes(payload.columns, payload.rows)
        media = "application/json"
        ext = "json"
    elif fmt == "excel":
        data = export_excel_bytes(payload.columns, payload.rows)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ext = "xlsx"
    else:
        data = export_pdf_bytes(payload.title, payload.columns, payload.rows, payload.summary)
        media = "application/pdf"
        ext = "pdf"

    record_report_execution(
        db=db,
        workspace_id=tenant.workspace.id,
        user_id=tenant.user.id,
        export_format=fmt,
        row_count=len(payload.rows),
    )

    return Response(
        content=data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="querycraft_report.{ext}"'},
    )


@router.post("/schedules", status_code=201)
def create_schedule(
    payload: ScheduledReportCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Create a recurring scheduled report with email delivery recipients."""
    sched = ScheduledReport(
        workspace_id=tenant.workspace.id,
        owner_id=tenant.user.id,
        name=payload.name.strip(),
        datasource_id=payload.datasource_id,
        sql_text=payload.sql_text,
        export_format=payload.export_format,
        template_name=payload.template_name,
        cron_expression=payload.cron_expression,
        recipients_csv=",".join(payload.recipients),
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


@router.get("/schedules")
def list_schedules(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List scheduled reports in the active workspace."""
    return list(
        db.scalars(
            select(ScheduledReport)
            .where(ScheduledReport.workspace_id == tenant.workspace.id)
            .order_by(ScheduledReport.created_at.desc())
        ).all()
    )


@router.post("/schedules/{schedule_id}/run")
def run_scheduled_report(
    schedule_id: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Trigger immediate delivery for a scheduled report."""
    sched = db.scalar(
        select(ScheduledReport).where(
            ScheduledReport.id == schedule_id,
            ScheduledReport.workspace_id == tenant.workspace.id,
        )
    )
    if not sched:
        raise HTTPException(status_code=404, detail="Scheduled report not found")
    recipients = [r for r in sched.recipients_csv.split(",") if r.strip()]
    delivery = deliver_report_email(recipients, sched.name, sched.export_format)
    rec = record_report_execution(
        db=db,
        workspace_id=tenant.workspace.id,
        user_id=tenant.user.id,
        export_format=sched.export_format,
        row_count=0,
        report_id=sched.id,
        delivered_to=sched.recipients_csv,
    )
    return {"execution_id": rec.id, "delivery": delivery}


@router.get("/history")
def report_history(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List past report export and delivery history."""
    return list(
        db.scalars(
            select(ReportExecution)
            .where(ReportExecution.workspace_id == tenant.workspace.id)
            .order_by(ReportExecution.created_at.desc())
            .limit(100)
        ).all()
    )
