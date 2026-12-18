"""Pre-flight query cost estimator using EXPLAIN heuristics (pending threshold tuning)."""
def estimate_query_cost_tier(plan_rows: list[dict]) -> str:
    text = str(plan_rows).lower()
    if "scan" in text and "index" not in text:
        return "medium"
    return "low"
