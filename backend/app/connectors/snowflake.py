"""Snowflake read-only connector adapter (pending snowflake-connector-python dependency review)."""
from app.connectors.base import BaseConnector, TableSchema


class SnowflakeConnector(BaseConnector):
    dialect = "snowflake"

    def __init__(self, account: str, warehouse: str, database: str, schema: str = "PUBLIC") -> None:
        self.account = account
        self.warehouse = warehouse
        self.database = database
        self.schema = schema

    def test_connection(self) -> tuple[bool, str]:
        return False, "Snowflake driver not configured in runtime environment"

    def discover_schema(self) -> list[TableSchema]:
        return []

    def execute_read_only(self, sql: str, max_rows: int = 1000, timeout_seconds: int = 15) -> dict:
        raise NotImplementedError("Snowflake execution requires snowflake-connector-python")
