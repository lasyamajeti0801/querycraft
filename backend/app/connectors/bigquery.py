"""Google BigQuery read-only connector adapter (pending service account testing)."""
from app.connectors.base import BaseConnector, TableSchema


class BigQueryConnector(BaseConnector):
    dialect = "bigquery"

    def __init__(self, project_id: str, dataset_id: str) -> None:
        self.project_id = project_id
        self.dataset_id = dataset_id

    def test_connection(self) -> tuple[bool, str]:
        return False, "BigQuery client requires GCP credentials JSON"

    def discover_schema(self) -> list[TableSchema]:
        return []

    def execute_read_only(self, sql: str, max_rows: int = 1000, timeout_seconds: int = 15) -> dict:
        raise NotImplementedError("BigQuery execution requires google-cloud-bigquery")
