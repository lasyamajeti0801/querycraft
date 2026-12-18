from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class GeneratedSQLResult:
    sql: str
    dialect: str
    pattern_used: str
    explanation: str


def build_schema_ddl_prompt(schema_tables: list[dict[str, Any]]) -> str:
    """Format discovered table and column metadata into a compact DDL prompt."""
    lines: list[str] = []
    for table in schema_tables:
        cols = ", ".join(f"{c['name']} {c['type']}" for c in table.get("columns", []))
        lines.append(f"TABLE {table['name']} ({cols});")
    return "\n".join(lines)


def generate_sql_from_nl(
    question: str,
    schema_tables: list[dict[str, Any]],
    dialect: str = "sqlite",
    limit: Optional[int] = None,
) -> GeneratedSQLResult:
    """Generate dialect-aware SQL from natural language and schema metadata."""
    if not schema_tables:
        return GeneratedSQLResult(
            sql="SELECT 1 AS status;",
            dialect=dialect,
            pattern_used="diagnostic",
            explanation="No tables discovered in target data source.",
        )

    primary = schema_tables[0]
    t_name = primary["name"]
    cols = primary.get("columns", [])
    col_names = [c["name"] for c in cols]
    sel = ", ".join(col_names[:6]) if col_names else "*"
    row_limit = limit or 100
    sql = f"SELECT {sel}\nFROM {t_name}\nLIMIT {row_limit};"
    return GeneratedSQLResult(
        sql=sql,
        dialect=dialect,
        pattern_used="select_basic",
        explanation=f"Selects up to {row_limit} records from {t_name}.",
    )
