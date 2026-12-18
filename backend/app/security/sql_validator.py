from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from app.sql.transpiler import normalize_dialect

FORBIDDEN_EXPRESSIONS = tuple(
    cls
    for cls in (
        getattr(exp, name, None)
        for name in ("Drop", "Delete", "Update", "Insert", "Alter", "Create", "Command", "Grant", "Revoke")
    )
    if cls is not None
)


@dataclass
class SQLValidationResult:
    valid: bool
    read_only: bool
    reason: str = ""
    normalized_sql: str = ""


def validate_read_only_sql(sql: str, dialect: str = "sqlite") -> SQLValidationResult:
    """Validate SQL syntax and enforce strictly read-only SELECT / WITH queries via SQLGlot AST."""
    if not sql or not sql.strip():
        return SQLValidationResult(valid=False, read_only=False, reason="Empty SQL query")

    norm = normalize_dialect(dialect)
    try:
        parsed_list = sqlglot.parse(sql, read=norm)
    except Exception as exc:
        return SQLValidationResult(valid=False, read_only=False, reason=f"SQL syntax error: {exc}")

    statements = [s for s in parsed_list if s is not None]
    if len(statements) != 1:
        return SQLValidationResult(
            valid=False,
            read_only=False,
            reason="Multiple SQL statements are prohibited",
        )

    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union)):
        return SQLValidationResult(
            valid=False,
            read_only=False,
            reason=f"Only read-only SELECT queries are allowed (got {type(stmt).__name__})",
        )

    for forbidden in FORBIDDEN_EXPRESSIONS:
        if stmt.find(forbidden) is not None:
            return SQLValidationResult(
                valid=False,
                read_only=False,
                reason=f"Forbidden SQL operation detected: {forbidden.__name__}",
            )

    return SQLValidationResult(
        valid=True,
        read_only=True,
        normalized_sql=stmt.sql(dialect=norm),
    )
