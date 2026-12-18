from dataclasses import dataclass
from typing import Any, Optional

from app.sql.patterns import infer_join_relationship, pick_columns_by_role
from app.sql.transpiler import normalize_dialect, transpile_sql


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
    """Generate dialect-aware SQL supporting SELECT, JOIN, GROUP BY, and aggregations."""
    if not schema_tables:
        return GeneratedSQLResult(
            sql="SELECT 1 AS status;",
            dialect=dialect,
            pattern_used="diagnostic",
            explanation="No tables discovered in target data source.",
        )

    q = question.lower()
    primary = schema_tables[0]
    t_name = primary["name"]
    numeric, _dates, dims = pick_columns_by_role(primary)
    row_limit = limit or 100

    # Check multi-table JOIN aggregation
    join_info = infer_join_relationship(schema_tables) if any(k in q for k in ("join", "customer", "product", "department", "with")) else None
    if join_info and numeric:
        t1, k1, t2, k2 = join_info
        _, _, t2_dims = pick_columns_by_role(schema_tables[1])
        dim_col = f"{t2}.{t2_dims[0]}" if t2_dims else f"{t2}.{k2}"
        metric = numeric[0]
        raw_sql = (
            f"SELECT {dim_col} AS category, COUNT(*) AS record_count, SUM({t1}.{metric}) AS total_{metric}\n"
            f"FROM {t1}\n"
            f"INNER JOIN {t2} ON {t1}.{k1} = {t2}.{k2}\n"
            f"GROUP BY {dim_col}\n"
            f"ORDER BY total_{metric} DESC\n"
            f"LIMIT {row_limit}"
        )
        final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
        return GeneratedSQLResult(
            sql=final_sql,
            dialect=dialect,
            pattern_used="join_aggregation",
            explanation=f"Joins {t1} with {t2} on {k1}={k2} and aggregates {metric}.",
        )

    if any(k in q for k in ("total", "sum", "average", "avg", "count", "by ")) and (numeric or dims):
        agg_fn = "AVG" if ("average" in q or "avg" in q) else "COUNT" if ("count" in q or "how many" in q) else "SUM"
        metric = next((m for m in numeric if m.lower() in q), numeric[0] if numeric else "*")
        dim = next((d for d in dims if d.lower() in q), dims[0] if dims else None)
        agg_expr = "COUNT(*)" if (agg_fn == "COUNT" and metric == "*") else f"{agg_fn}({metric})"
        alias = "record_count" if agg_expr == "COUNT(*)" else f"{agg_fn.lower()}_{metric}"

        if dim:
            raw_sql = (
                f"SELECT {dim}, {agg_expr} AS {alias}\n"
                f"FROM {t_name}\n"
                f"GROUP BY {dim}\n"
                f"ORDER BY {alias} DESC\n"
                f"LIMIT {row_limit}"
            )
            pattern = "group_by_aggregation"
            expl = f"Groups {t_name} by {dim} and computes {agg_expr}."
        else:
            raw_sql = f"SELECT {agg_expr} AS {alias}\nFROM {t_name}"
            pattern = "scalar_aggregation"
            expl = f"Computes overall {agg_expr} across {t_name}."

        final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
        return GeneratedSQLResult(sql=final_sql, dialect=dialect, pattern_used=pattern, explanation=expl)

    col_names = [c["name"] for c in primary.get("columns", [])]
    sel = ", ".join(col_names[:6]) if col_names else "*"
    raw_sql = f"SELECT {sel}\nFROM {t_name}\nLIMIT {row_limit}"
    final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
    return GeneratedSQLResult(
        sql=final_sql,
        dialect=dialect,
        pattern_used="select_basic",
        explanation=f"Selects up to {row_limit} records from {t_name}.",
    )
