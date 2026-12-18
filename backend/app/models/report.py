from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, generate_uuid


class ScheduledReport(Base, TimestampMixin, TenantMixin):
    """Scheduled analytical report configuration with email recipients and template."""

    __tablename__ = "scheduled_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    datasource_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    sql_text: Mapped[str] = mapped_column(Text, nullable=False)
    export_format: Mapped[str] = mapped_column(String(16), default="pdf", nullable=False)  # csv|json|excel|pdf
    template_name: Mapped[str] = mapped_column(String(64), default="executive_brief", nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(64), default="0 8 * * 1", nullable=False)
    recipients_csv: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ReportExecution(Base, TimestampMixin, TenantMixin):
    """Audit and history record of generated/exported reports."""

    __tablename__ = "report_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    report_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("scheduled_reports.id", ondelete="SET NULL"), nullable=True
    )
    triggered_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    export_format: Mapped[str] = mapped_column(String(16), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="completed", nullable=False)
    delivered_to: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
