from typing import Any

from app.connectors.sql_connectors import SQLAlchemyConnector
from app.models.datasource import DataSource
from app.services.schema_service import get_connector_for_datasource


def get_query_execution_plan(ds: DataSource, sql: str) -> dict[str, Any]:
    """Run dialect-appropriate EXPLAIN against the connected read-only data source."""
    connector: SQLAlchemyConnector = get_connector_for_datasource(ds)
    clean_sql = sql.strip().rstrip(";")
    if ds.db_type == "sqlite":
        explain_sql = f"EXPLAIN QUERY PLAN {clean_sql}"
    elif ds.db_type == "postgresql":
        explain_sql = f"EXPLAIN (FORMAT JSON) {clean_sql}"
    elif ds.db_type == "mysql":
        explain_sql = f"EXPLAIN {clean_sql}"
    else:
        return {"dialect": ds.db_type, "plan": [{"detail": "EXPLAIN preview not enabled for this dialect"}]}

    res = connector.execute_read_only(explain_sql, max_rows=200, timeout_seconds=10)
    return {"dialect": ds.db_type, "plan": res["rows"], "execution_ms": res["execution_ms"]}
