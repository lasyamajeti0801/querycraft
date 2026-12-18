from typing import Any

import numpy as np
import pandas as pd


def compute_statistical_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute Pandas/NumPy observed descriptive statistics and data quality indicators."""
    if not rows:
        return {"row_count": 0, "numeric_stats": {}, "data_quality": {"missing_cells": 0, "completeness_pct": 100.0}}

    df = pd.DataFrame(rows)
    total_cells = int(df.size)
    missing_cells = int(df.isna().sum().sum())
    completeness = round(((total_cells - missing_cells) / total_cells) * 100, 2) if total_cells else 100.0

    numeric_stats: dict[str, Any] = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            clean = df[col].dropna().astype(float)
            if clean.empty:
                continue
            growth_pct = None
            if len(clean) >= 2 and clean.iloc[0] != 0:
                growth_pct = round(((float(clean.iloc[-1]) - float(clean.iloc[0])) / abs(float(clean.iloc[0]))) * 100, 2)
            numeric_stats[str(col)] = {
                "count": int(clean.count()),
                "sum": round(float(clean.sum()), 4),
                "mean": round(float(clean.mean()), 4),
                "median": round(float(clean.median()), 4),
                "std": round(float(clean.std(ddof=0)), 4),
                "min": round(float(clean.min()), 4),
                "max": round(float(clean.max()), 4),
                "p95": round(float(np.percentile(clean, 95)), 4),
                "first_to_last_growth_pct": growth_pct,
            }

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "numeric_stats": numeric_stats,
        "data_quality": {
            "missing_cells": missing_cells,
            "duplicate_rows": int(df.duplicated().sum()),
            "completeness_pct": completeness,
        },
    }


def build_pivot_table(
    rows: list[dict[str, Any]], index_col: str, columns_col: str, value_col: str
) -> dict[str, Any]:
    """Generate a pivot table matrix from query result rows."""
    if not rows:
        return {"columns": [], "rows": []}
    df = pd.DataFrame(rows)
    if index_col not in df.columns or columns_col not in df.columns or value_col not in df.columns:
        return {"columns": [], "rows": []}

    piv = pd.pivot_table(df, index=index_col, columns=columns_col, values=value_col, aggfunc="sum", fill_value=0).reset_index()
    piv.columns = [str(c) for c in piv.columns]
    return {"columns": list(piv.columns), "rows": piv.to_dict(orient="records")}
