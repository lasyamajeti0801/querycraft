from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from app.core.config import get_settings
from app.sql.transpiler import normalize_dialect


@dataclass
class ComplexityReport:
    allowed: bool
    join_count: int
    subquery_depth: int
    enforced_sql: str
    reason: str = ""


def _max_subquery_depth(node: exp.Expression, depth: int = 0) -> int:
    subqueries = list(node.find_all(exp.Subquery))
    if not subqueries:
        return depth
    max_d = depth + 1
    for sq in subqueries:
        if sq is not node:
            max_d = max(max_d, _max_subquery_depth(sq, depth + 1))
    return max_d


def enforce_complexity_and_limit(
    sql: str,
    dialect: str = "sqlite",
    max_rows: int | None = None,
    max_joins: int | None = None,
    max_subquery_depth: int | None = None,
) -> ComplexityReport:
    """Enforce JOIN limits, subquery nesting limits, and inject/cap LIMIT clauses."""
    settings = get_settings()
    row_cap = max_rows or settings.sql_max_rows
    join_cap = max_joins or settings.sql_max_joins
    depth_cap = max_subquery_depth or settings.sql_max_subquery_depth

    norm = normalize_dialect(dialect)
    parsed = sqlglot.parse_one(sql, read=norm)

    joins = list(parsed.find_all(exp.Join))
    join_count = len(joins)
    if join_count > join_cap:
        return ComplexityReport(
            allowed=False,
            join_count=join_count,
            subquery_depth=0,
            enforced_sql=sql,
            reason=f"Query exceeds maximum allowed JOINs ({join_count} > {join_cap})",
        )

    sub_depth = len(list(parsed.find_all(exp.Subquery)))
    if sub_depth > depth_cap:
        return ComplexityReport(
            allowed=False,
            join_count=join_count,
            subquery_depth=sub_depth,
            enforced_sql=sql,
            reason=f"Query exceeds maximum subquery nesting ({sub_depth} > {depth_cap})",
        )

    # Cap or inject LIMIT
    limit_node = parsed.args.get("limit")
    if isinstance(parsed, exp.Select):
        if limit_node and isinstance(limit_node.expression, exp.Literal):
            try:
                requested = int(limit_node.expression.this)
                if requested > row_cap:
                    parsed.set("limit", exp.Limit(expression=exp.Literal.number(row_cap)))
            except ValueError:
                parsed.set("limit", exp.Limit(expression=exp.Literal.number(row_cap)))
        elif not limit_node:
            parsed.set("limit", exp.Limit(expression=exp.Literal.number(row_cap)))

    return ComplexityReport(
        allowed=True,
        join_count=join_count,
        subquery_depth=sub_depth,
        enforced_sql=parsed.sql(dialect=norm),
    )
