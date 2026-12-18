import sqlglot

DIALECT_MAP = {
    "postgresql": "postgres",
    "postgres": "postgres",
    "mysql": "mysql",
    "sqlite": "sqlite",
    "mssql": "tsql",
    "tsql": "tsql",
}


def normalize_dialect(dialect: str) -> str:
    """Map QueryCraft connector names to SQLGlot dialect identifiers."""
    return DIALECT_MAP.get((dialect or "sqlite").lower(), "sqlite")


def transpile_sql(sql: str, source_dialect: str = "sqlite", target_dialect: str = "postgres") -> str:
    """Transpile SQL safely across PostgreSQL, MySQL, SQLite, and T-SQL dialects."""
    src = normalize_dialect(source_dialect)
    dst = normalize_dialect(target_dialect)
    statements = sqlglot.transpile(sql, read=src, write=dst, pretty=True)
    return ";\n".join(statements) + (";" if statements else "")
