import re
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def sanitize_table_name(name: str) -> str:
    """Normalize a dataset name into a safe SQLite table identifier."""
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower()).strip("_")
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"ds_{cleaned}"
    return cleaned[:64]


def load_dataframe_from_file(file_path: str, source_format: str) -> pd.DataFrame:
    """Load CSV or Excel file into a Pandas DataFrame with validation."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Uploaded file not found: {file_path}")

    fmt = source_format.lower()
    if fmt == "csv":
        df = pd.read_csv(path)
    elif fmt in {"excel", "xlsx", "xls"}:
        df = pd.read_excel(path, engine="openpyxl")
    else:
        raise ValueError(f"Unsupported file format: {source_format}")

    if df.empty or len(df.columns) == 0:
        raise ValueError("Uploaded dataset contains no columns or rows")

    # Normalize column names for clean SQL querying
    df.columns = [re.sub(r"[^a-zA-Z0-9_]+", "_", str(c).strip()).strip("_") or f"col_{i}" for i, c in enumerate(df.columns)]
    return df


def persist_dataframe_to_sqlite(df: pd.DataFrame, sqlite_path: str, table_name: str) -> dict[str, Any]:
    """Persist a DataFrame into an analytical SQLite database for SQL querying."""
    Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)
    safe_table = sanitize_table_name(table_name)
    conn = sqlite3.connect(sqlite_path)
    try:
        df.to_sql(safe_table, conn, if_exists="replace", index=False)
    finally:
        conn.close()
    return {"table_name": safe_table, "row_count": int(len(df)), "column_count": int(len(df.columns))}
