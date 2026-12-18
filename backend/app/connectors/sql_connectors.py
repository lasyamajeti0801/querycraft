import sqlite3
import time
from typing import Any, Optional
from urllib.parse import quote_plus

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool

from app.connectors.base import BaseConnector, TableSchema

_ENGINE_POOL: dict[str, Engine] = {}

SUPPORTED_DB_TYPES = {"postgresql", "mysql", "sqlite", "mssql"}


def build_sqlalchemy_uri(
    db_type: str,
    host: Optional[str] = None,
    port: Optional[int] = None,
    database_name: Optional[str] = None,
    username: Optional[str] = None,
    password: Optional[str] = None,
    connection_uri: Optional[str] = None,
) -> str:
    """Build a SQLAlchemy connection URI for supported enterprise databases."""
    if connection_uri:
        return connection_uri

    kind = db_type.lower()
    if kind == "sqlite":
        path = database_name or ":memory:"
        return f"sqlite:///{path}"

    user_enc = quote_plus(username or "")
    pass_enc = quote_plus(password or "")
    auth = f"{user_enc}:{pass_enc}@" if username else ""
    host_str = host or "localhost"

    if kind == "postgresql":
        p = port or 5432
        return f"postgresql+psycopg2://{auth}{host_str}:{p}/{database_name or 'postgres'}"
    if kind == "mysql":
        p = port or 3306
        return f"mysql+pymysql://{auth}{host_str}:{p}/{database_name or ''}"
    if kind == "mssql":
        p = port or 1433
        return (
            f"mssql+pyodbc://{auth}{host_str}:{p}/{database_name or 'master'}"
            "?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
        )
    raise ValueError(f"Unsupported database type: {db_type}")


class SQLAlchemyConnector(BaseConnector):
    """Unified read-only SQLAlchemy connector with connection pooling for Postgres/MySQL/SQLite/MSSQL."""

    def __init__(self, cache_key: str, db_type: str, uri: str) -> None:
        self.cache_key = cache_key
        self.db_type = db_type.lower()
        self.dialect = {"postgresql": "postgres", "mysql": "mysql", "sqlite": "sqlite", "mssql": "tsql"}.get(
            self.db_type, "ansi"
        )
        self.uri = uri

    def _get_engine(self) -> Engine:
        if self.cache_key in _ENGINE_POOL:
            return _ENGINE_POOL[self.cache_key]

        is_sqlite = self.db_type == "sqlite" or self.uri.startswith("sqlite")
        if is_sqlite:
            eng = create_engine(self.uri, connect_args={"check_same_thread": False}, pool_pre_ping=True)
        else:
            eng = create_engine(
                self.uri,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
                pool_recycle=1800,
            )
        _ENGINE_POOL[self.cache_key] = eng
        return eng

    def test_connection(self) -> tuple[bool, str]:
        try:
            eng = self._get_engine()
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True, f"Connected successfully to {self.db_type}"
        except Exception as exc:
            return False, str(exc)

    def discover_schema(self) -> list[TableSchema]:
        eng = self._get_engine()
        inspector = inspect(eng)
        tables: list[TableSchema] = []
        for table_name in inspector.get_table_names():
            cols = []
            for col in inspector.get_columns(table_name):
                cols.append(
                    {
                        "name": col["name"],
                        "type": str(col["type"]),
                        "nullable": bool(col.get("nullable", True)),
                    }
                )
            tables.append(TableSchema(name=table_name, columns=cols))
        return tables

    def _apply_read_only_guards(self, conn, timeout_seconds: int) -> None:
        if self.db_type == "postgresql":
            conn.execute(text("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY"))
            conn.execute(text(f"SET LOCAL statement_timeout = {int(timeout_seconds) * 1000}"))
        elif self.db_type == "mysql":
            conn.execute(text("SET SESSION TRANSACTION READ ONLY"))
            conn.execute(text(f"SET SESSION max_execution_time = {int(timeout_seconds) * 1000}"))
        elif self.db_type == "sqlite":
            conn.execute(text("PRAGMA query_only = ON"))

    def execute_read_only(self, sql: str, max_rows: int = 1000, timeout_seconds: int = 15) -> dict[str, Any]:
        started = time.perf_counter()
        if self.db_type == "sqlite" and self.uri.startswith("sqlite:///"):
            db_path = self.uri.replace("sqlite:///", "", 1)
            if db_path != ":memory:":
                ro_conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=timeout_seconds)
                try:
                    cur = ro_conn.cursor()
                    cur.execute(sql)
                    columns = [d[0] for d in (cur.description or [])]
                    rows = [dict(zip(columns, r)) for r in cur.fetchmany(max_rows)]
                    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
                    return {"columns": columns, "rows": rows, "row_count": len(rows), "execution_ms": elapsed_ms}
                finally:
                    ro_conn.close()

        eng = self._get_engine()
        with eng.connect() as conn:
            self._apply_read_only_guards(conn, timeout_seconds)
            result = conn.execute(text(sql))
            columns = list(result.keys())
            fetched = result.fetchmany(max_rows)
            rows = [dict(zip(columns, row)) for row in fetched]
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return {"columns": columns, "rows": rows, "row_count": len(rows), "execution_ms": elapsed_ms}


def invalidate_connector_pool(cache_key: str) -> None:
    """Dispose and remove a cached SQLAlchemy engine pool."""
    eng = _ENGINE_POOL.pop(cache_key, None)
    if eng is not None:
        eng.dispose()
