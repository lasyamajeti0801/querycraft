from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class TableSchema:
    name: str
    columns: list[dict[str, Any]]


class BaseConnector(ABC):
    """Abstract interface for read-only database connectors."""

    dialect: str = "ansi"

    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Verify connectivity and return (ok, message)."""

    @abstractmethod
    def discover_schema(self) -> list[TableSchema]:
        """Inspect available tables and column metadata."""

    @abstractmethod
    def execute_read_only(self, sql: str, max_rows: int = 1000, timeout_seconds: int = 15) -> dict[str, Any]:
        """Execute a validated read-only SELECT query and return columns + rows."""
