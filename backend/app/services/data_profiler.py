from typing import Any

import numpy as np
import pandas as pd


def profile_dataframe(df: pd.DataFrame, preview_rows: int = 20) -> dict[str, Any]:
    """Compute column type detection, missing values, duplicates, and summary statistics."""
    row_count = int(len(df))
    col_count = int(len(df.columns))
    duplicate_rows = int(df.duplicated().sum())

    columns_profile: list[dict[str, Any]] = []
    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum())
        unique_count = int(series.nunique(dropna=True))

        if pd.api.types.is_numeric_dtype(series):
            inferred_type = "numeric"
            stats = {
                "min": None if series.dropna().empty else float(np.nanmin(series)),
                "max": None if series.dropna().empty else float(np.nanmax(series)),
                "mean": None if series.dropna().empty else round(float(np.nanmean(series)), 4),
            }
        elif pd.api.types.is_datetime64_any_dtype(series):
            inferred_type = "datetime"
            stats = {}
        elif pd.api.types.is_bool_dtype(series):
            inferred_type = "boolean"
            stats = {}
        else:
            inferred_type = "string"
            stats = {}

        columns_profile.append(
            {
                "name": str(col),
                "dtype": str(series.dtype),
                "inferred_type": inferred_type,
                "missing_count": missing_count,
                "missing_pct": round((missing_count / row_count) * 100, 2) if row_count else 0.0,
                "unique_count": unique_count,
                "stats": stats,
            }
        )

    preview_df = df.head(preview_rows).replace({np.nan: None})
    return {
        "row_count": row_count,
        "column_count": col_count,
        "duplicate_rows": duplicate_rows,
        "columns": columns_profile,
        "preview": preview_df.to_dict(orient="records"),
    }
