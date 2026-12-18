"""Dashboard layout snapshot & rollback history service (pending migration review)."""
import json


def serialize_dashboard_snapshot(dashboard_name: str, widgets: list[dict]) -> str:
    return json.dumps({"name": dashboard_name, "widgets": widgets})
