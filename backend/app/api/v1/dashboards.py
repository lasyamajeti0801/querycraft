from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.dashboard import Dashboard, DashboardShare, DashboardWidget
from app.schemas.dashboard import (
    DashboardCreate,
    DashboardResponse,
    DashboardShareRequest,
    DashboardUpdate,
    WidgetCreate,
    WidgetResponse,
    WidgetUpdate,
)
from app.services.dashboard_templates import DASHBOARD_TEMPLATES, instantiate_dashboard_template

router = APIRouter(prefix="/dashboards", tags=["Dashboard Builder"])


@router.get("/templates")
def list_templates(_tenant: TenantContext = Depends(get_tenant_context)):
    """List pre-built dashboard templates."""
    return [
        {"key": k, "name": v["name"], "description": v["description"], "widget_count": len(v["widgets"])}
        for k, v in DASHBOARD_TEMPLATES.items()
    ]


@router.post("/templates/{template_key}", response_model=DashboardResponse, status_code=201)
def create_from_template(
    template_key: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Instantiate a dashboard from an enterprise template."""
    return instantiate_dashboard_template(db, tenant.workspace.id, tenant.user.id, template_key)


@router.post("", response_model=DashboardResponse, status_code=201)
def create_dashboard(
    payload: DashboardCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Create a new saved dashboard inside the active workspace."""
    dash = Dashboard(
        workspace_id=tenant.workspace.id,
        owner_id=tenant.user.id,
        name=payload.name.strip(),
        description=payload.description,
        auto_refresh_seconds=payload.auto_refresh_seconds,
        filters_json=payload.filters_json,
    )
    db.add(dash)
    db.commit()
    db.refresh(dash)
    return dash


@router.get("", response_model=list[DashboardResponse])
def list_dashboards(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List dashboards scoped to the active workspace."""
    return list(
        db.scalars(
            select(Dashboard)
            .where(Dashboard.workspace_id == tenant.workspace.id)
            .order_by(Dashboard.created_at.desc())
        ).all()
    )


@router.patch("/{dashboard_id}", response_model=DashboardResponse)
def update_dashboard(
    dashboard_id: str,
    payload: DashboardUpdate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Update dashboard metadata, auto-refresh, filters, or sharing state."""
    dash = db.scalar(
        select(Dashboard).where(Dashboard.id == dashboard_id, Dashboard.workspace_id == tenant.workspace.id)
    )
    if not dash:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    for field in ("name", "description", "auto_refresh_seconds", "filters_json", "is_shared"):
        val = getattr(payload, field)
        if val is not None:
            setattr(dash, field, val)
    db.commit()
    db.refresh(dash)
    return dash


@router.post("/{dashboard_id}/widgets", response_model=WidgetResponse, status_code=201)
def add_widget(
    dashboard_id: str,
    payload: WidgetCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Add a resizable chart or KPI widget to a dashboard."""
    dash = db.scalar(
        select(Dashboard).where(Dashboard.id == dashboard_id, Dashboard.workspace_id == tenant.workspace.id)
    )
    if not dash:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    widget = DashboardWidget(
        workspace_id=tenant.workspace.id,
        dashboard_id=dash.id,
        title=payload.title,
        chart_type=payload.chart_type,
        datasource_id=payload.datasource_id,
        sql_text=payload.sql_text,
        grid_x=payload.grid_x,
        grid_y=payload.grid_y,
        grid_w=payload.grid_w,
        grid_h=payload.grid_h,
    )
    db.add(widget)
    db.commit()
    db.refresh(widget)
    return widget


@router.patch("/{dashboard_id}/widgets/{widget_id}", response_model=WidgetResponse)
def update_widget(
    dashboard_id: str,
    widget_id: str,
    payload: WidgetUpdate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Persist drag-and-drop position or chart resize dimensions for a widget."""
    widget = db.scalar(
        select(DashboardWidget).where(
            DashboardWidget.id == widget_id,
            DashboardWidget.dashboard_id == dashboard_id,
            DashboardWidget.workspace_id == tenant.workspace.id,
        )
    )
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    for field in ("title", "chart_type", "grid_x", "grid_y", "grid_w", "grid_h"):
        val = getattr(payload, field)
        if val is not None:
            setattr(widget, field, val)
    db.commit()
    db.refresh(widget)
    return widget


@router.post("/{dashboard_id}/share", status_code=201)
def share_dashboard(
    dashboard_id: str,
    payload: DashboardShareRequest,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Share a dashboard with another user in the workspace."""
    dash = db.scalar(
        select(Dashboard).where(Dashboard.id == dashboard_id, Dashboard.workspace_id == tenant.workspace.id)
    )
    if not dash:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    dash.is_shared = True
    share = DashboardShare(
        workspace_id=tenant.workspace.id,
        dashboard_id=dash.id,
        shared_with_user_id=payload.user_id,
        permission=payload.permission,
    )
    db.add(share)
    db.commit()
    return {"dashboard_id": dash.id, "shared_with_user_id": payload.user_id, "permission": payload.permission}


@router.delete("/{dashboard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dashboard(
    dashboard_id: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Delete a dashboard and its widgets."""
    dash = db.scalar(
        select(Dashboard).where(Dashboard.id == dashboard_id, Dashboard.workspace_id == tenant.workspace.id)
    )
    if not dash:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    db.delete(dash)
    db.commit()
