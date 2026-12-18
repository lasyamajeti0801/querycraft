"""DuckDB dialect transpilation helper (pending duckdb connector integration)."""
import sqlglot


def transpile_to_duckdb(sql: str, source_dialect: str = "postgres") -> str:
    return ";\n".join(sqlglot.transpile(sql, read=source_dialect, write="duckdb", pretty=True))
