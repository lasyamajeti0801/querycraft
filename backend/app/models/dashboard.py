from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantMixin, TimestampMixin, generate_uuid


class Dashboard(Base, TimestampMixin, TenantMixin):
    """Saved interactive analytics dashboard."""

    __tablename__ = "dashboards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    template_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    auto_refresh_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    filters_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    widgets: Mapped[list["DashboardWidget"]] = relationship(
        back_populates="dashboard", cascade="all, delete-orphan"
    )


class DashboardWidget(Base, TimestampMixin, TenantMixin):
    """Resizable, draggable chart/KPI widget inside a Dashboard."""

    __tablename__ = "dashboard_widgets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    dashboard_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dashboards.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    chart_type: Mapped[str] = mapped_column(String(32), default="bar", nullable=False)
    datasource_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    sql_text: Mapped[str] = mapped_column(Text, nullable=False)
    grid_x: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    grid_y: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    grid_w: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    grid_h: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    config_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    dashboard: Mapped["Dashboard"] = relationship(back_populates="widgets")


class DashboardShare(Base, TimestampMixin, TenantMixin):
    """Explicit dashboard sharing permissions."""

    __tablename__ = "dashboard_shares"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    dashboard_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dashboards.id", ondelete="CASCADE"), index=True, nullable=False
    )
    shared_with_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    permission: Mapped[str] = mapped_column(String(16), default="view", nullable=False)  # view | edit
