"""Locust load test profile for QueryCraft API endpoints (pending staging target)."""
def build_health_target_path() -> str:
    return "/api/v1/health"
