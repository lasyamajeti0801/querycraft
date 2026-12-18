from typing import Any

import pandas as pd


def recommend_visualizations(columns: list[str], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Recommend suitable chart types (KPI, Bar, Line, Area, Pie, Scatter, Heatmap, Histogram, Pivot, Trend)."""
    if not columns or not rows:
        return [{"chart_type": "kpi", "reason": "No rows returned; fallback to summary card"}]

    df = pd.DataFrame(rows)
    numeric_cols = [c for c in columns if pd.api.types.is_numeric_dtype(df[c])]
    non_numeric = [c for c in columns if c not in numeric_cols]
    date_cols = [
        c for c in non_numeric if any(k in c.lower() for k in ("date", "month", "period", "time", "year", "day"))
    ]
    cat_cols = [c for c in non_numeric if c not in date_cols]

    recs: list[dict[str, Any]] = []

    if len(rows) == 1 and len(numeric_cols) >= 1:
        recs.append({"chart_type": "kpi", "x": None, "y": numeric_cols[0], "reason": "Single aggregate metric"})

    if date_cols and numeric_cols:
        recs.append({"chart_type": "line", "x": date_cols[0], "y": numeric_cols[0], "reason": "Time-series metric trend"})
        recs.append({"chart_type": "area", "x": date_cols[0], "y": numeric_cols[0], "reason": "Cumulative time volume"})
        recs.append({"chart_type": "trend", "x": date_cols[0], "y": numeric_cols[0], "reason": "Trend trajectory"})

    if cat_cols and numeric_cols:
        recs.append({"chart_type": "bar", "x": cat_cols[0], "y": numeric_cols[0], "reason": "Categorical comparison"})
        if len(rows) <= 8:
            recs.append({"chart_type": "pie", "x": cat_cols[0], "y": numeric_cols[0], "reason": "Share breakdown across <= 8 categories"})
        if len(numeric_cols) >= 2:
            recs.append({"chart_type": "comparative", "x": cat_cols[0], "y": numeric_cols[:2], "reason": "Multi-metric category comparison"})

    if len(numeric_cols) >= 2:
        recs.append({"chart_type": "scatter", "x": numeric_cols[0], "y": numeric_cols[1], "reason": "Correlation between two numeric measures"})

    if len(cat_cols) >= 2 and numeric_cols:
        recs.append({"chart_type": "heatmap", "x": cat_cols[0], "y": cat_cols[1], "value": numeric_cols[0], "reason": "Two-dimensional intensity matrix"})
        recs.append({"chart_type": "pivot", "index": cat_cols[0], "columns": cat_cols[1], "value": numeric_cols[0], "reason": "Cross-tabulated pivot table"})

    if numeric_cols and len(rows) >= 5:
        recs.append({"chart_type": "histogram", "x": numeric_cols[0], "reason": "Numeric value distribution"})

    if not recs:
        recs.append({"chart_type": "bar", "x": columns[0], "y": numeric_cols[0] if numeric_cols else columns[0], "reason": "Default tabular visual"})

    return recs
