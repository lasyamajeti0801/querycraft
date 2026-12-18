"""Parquet analytical file ingestion helper (pending pyarrow dependency review)."""
import pandas as pd


def load_parquet(file_path: str) -> pd.DataFrame:
    return pd.read_parquet(file_path)
