from typing import Any

import numpy as np
import pandas as pd


def detect_anomalies_and_trends(rows: list[dict[str, Any]], metric_col: str | None = None) -> dict[str, Any]:
    """Identify statistical anomalies (z-score / IQR) and linear trend slope on numeric columns."""
    if len(rows) < 3:
        return {"metric": metric_col, "anomalies": [], "trend_direction": "insufficient_data", "slope": 0.0}

    df = pd.DataFrame(rows)
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    target = metric_col if (metric_col and metric_col in numeric_cols) else (numeric_cols[0] if numeric_cols else None)
    if not target:
        return {"metric": None, "anomalies": [], "trend_direction": "non_numeric", "slope": 0.0}

    vals = df[target].dropna().astype(float).to_numpy()
    if len(vals) < 3:
        return {"metric": target, "anomalies": [], "trend_direction": "insufficient_data", "slope": 0.0}

    mean = float(np.mean(vals))
    std = float(np.std(vals))
    anomalies: list[dict[str, Any]] = []
    if std > 0:
        for idx, v in enumerate(vals):
            z = (float(v) - mean) / std
            if abs(z) >= 2.0:
                anomalies.append({"row_index": idx, "value": round(float(v), 4), "z_score": round(z, 2)})

    x = np.arange(len(vals), dtype=float)
    slope = float(np.polyfit(x, vals, 1)[0])
    direction = "upward" if slope > 1e-6 else "downward" if slope < -1e-6 else "flat"

    return {
        "metric": target,
        "anomalies": anomalies,
        "trend_direction": direction,
        "slope": round(slope, 4),
    }


def forecast_series(rows: list[dict[str, Any]], metric_col: str | None = None, horizon: int = 3) -> dict[str, Any]:
    """Generate simple linear trend projection for the next N periods."""
    if len(rows) < 2:
        return {"metric": metric_col, "forecast": []}

    df = pd.DataFrame(rows)
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    target = metric_col if (metric_col and metric_col in numeric_cols) else (numeric_cols[0] if numeric_cols else None)
    if not target:
        return {"metric": None, "forecast": []}

    vals = df[target].dropna().astype(float).to_numpy()
    if len(vals) < 2:
        return {"metric": target, "forecast": []}

    x = np.arange(len(vals), dtype=float)
    slope, intercept = np.polyfit(x, vals, 1)
    projections = [
        {"step": i + 1, "predicted_value": round(float(slope * (len(vals) + i) + intercept), 4)}
        for i in range(max(1, min(horizon, 12)))
    ]
    return {"metric": target, "method": "linear_regression_projection", "forecast": projections}
