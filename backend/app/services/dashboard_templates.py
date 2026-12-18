from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.dashboard import Dashboard, DashboardWidget

DASHBOARD_TEMPLATES = {
    "executive_overview": {
        "name": "Executive Revenue Overview",
        "description": "High-level KPIs, regional breakdown, and monthly growth trends.",
        "widgets": [
            {"title": "Total Revenue KPI", "chart_type": "kpi", "sql_text": "SELECT SUM(revenue) AS total_revenue FROM orders;", "grid_w": 6, "grid_h": 4},
            {"title": "Revenue Trend", "chart_type": "line", "sql_text": "SELECT month, SUM(revenue) AS revenue FROM orders GROUP BY month;", "grid_w": 6, "grid_h": 4},
            {"title": "Regional Mix", "chart_type": "bar", "sql_text": "SELECT region, SUM(revenue) AS revenue FROM orders GROUP BY region;", "grid_w": 12, "grid_h": 4},
        ],
    },
    "sales_pipeline": {
        "name": "Sales & Pipeline Performance",
        "description": "Conversion velocity, top segments, and quarterly targets.",
        "widgets": [
            {"title": "Pipeline by Stage", "chart_type": "bar", "sql_text": "SELECT stage, COUNT(*) AS deals FROM pipeline GROUP BY stage;", "grid_w": 6, "grid_h": 4},
            {"title": "Segment Share", "chart_type": "pie", "sql_text": "SELECT segment, SUM(amount) AS total FROM pipeline GROUP BY segment;", "grid_w": 6, "grid_h": 4},
        ],
    },
    "operations_health": {
        "name": "Operations & SLA Monitoring",
        "description": "Fulfillment throughput, latency distribution, and incident counts.",
        "widgets": [
            {"title": "Daily Volume", "chart_type": "area", "sql_text": "SELECT day, COUNT(*) AS jobs FROM jobs GROUP BY day;", "grid_w": 12, "grid_h": 4},
        ],
    },
}


def instantiate_dashboard_template(db: Session, workspace_id: str, owner_id: str, template_key: str) -> Dashboard:
    """Create a live Dashboard populated from a pre-built enterprise template."""
    tpl = DASHBOARD_TEMPLATES.get(template_key)
    if not tpl:
        raise HTTPException(status_code=404, detail=f"Unknown dashboard template: {template_key}")

    dash = Dashboard(
        workspace_id=workspace_id,
        owner_id=owner_id,
        name=tpl["name"],
        description=tpl["description"],
        template_key=template_key,
    )
    db.add(dash)
    db.flush()

    for idx, w in enumerate(tpl["widgets"]):
        db.add(
            DashboardWidget(
                workspace_id=workspace_id,
                dashboard_id=dash.id,
                title=w["title"],
                chart_type=w["chart_type"],
                sql_text=w["sql_text"],
                grid_x=0,
                grid_y=idx * 4,
                grid_w=w["grid_w"],
                grid_h=w["grid_h"],
            )
        )
    db.commit()
    db.refresh(dash)
    return dash
