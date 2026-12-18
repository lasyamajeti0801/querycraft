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
    """Generate dialect-aware SQL covering SELECT, JOIN, GROUP BY, CTEs, windows, dates, and comparative analysis."""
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
    numeric, dates, dims = pick_columns_by_role(primary)
    row_limit = limit or 100

    # Date-based trend and period-over-period comparative analysis
    if (dates and numeric) and any(k in q for k in ("trend", "monthly", "over time", "compare", "growth", "last 30", "last 7")):
        date_col = dates[0]
        metric = next((m for m in numeric if m.lower() in q), numeric[0])
        if any(k in q for k in ("compare", "growth", "versus", "vs", "period")):
            raw_sql = (
                f"WITH period_totals AS (\n"
                f"  SELECT SUBSTR(CAST({date_col} AS TEXT), 1, 7) AS period,\n"
                f"         SUM({metric}) AS period_value\n"
                f"  FROM {t_name}\n"
                f"  GROUP BY SUBSTR(CAST({date_col} AS TEXT), 1, 7)\n"
                f")\n"
                f"SELECT period, period_value,\n"
                f"       LAG(period_value) OVER (ORDER BY period) AS previous_period_value,\n"
                f"       period_value - COALESCE(LAG(period_value) OVER (ORDER BY period), 0) AS period_delta\n"
                f"FROM period_totals\n"
                f"ORDER BY period ASC\n"
                f"LIMIT {row_limit}"
            )
            pattern = "period_comparative_analysis"
            expl = f"Computes period-over-period {metric} comparison using LAG() over {date_col}."
        else:
            raw_sql = (
                f"SELECT SUBSTR(CAST({date_col} AS TEXT), 1, 7) AS period,\n"
                f"       SUM({metric}) AS total_{metric},\n"
                f"       COUNT(*) AS row_count\n"
                f"FROM {t_name}\n"
                f"GROUP BY SUBSTR(CAST({date_col} AS TEXT), 1, 7)\n"
                f"ORDER BY period ASC\n"
                f"LIMIT {row_limit}"
            )
            pattern = "date_trend_aggregation"
            expl = f"Aggregates {metric} chronologically by {date_col}."

        final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
        return GeneratedSQLResult(sql=final_sql, dialect=dialect, pattern_used=pattern, explanation=expl)

    # Window function & ranking CTE pattern
    if any(k in q for k in ("rank", "dense_rank", "top ", "running total", "cumulative", "window")) and numeric:
        metric = next((m for m in numeric if m.lower() in q), numeric[0])
        dim = next((d for d in dims if d.lower() in q), dims[0] if dims else "id")
        if "running total" in q or "cumulative" in q:
            raw_sql = (
                f"WITH ordered_metrics AS (\n"
                f"  SELECT {dim}, {metric},\n"
                f"         SUM({metric}) OVER (ORDER BY {dim}) AS running_total\n"
                f"  FROM {t_name}\n"
                f")\n"
                f"SELECT * FROM ordered_metrics LIMIT {row_limit}"
            )
            pattern = "window_running_total_cte"
            expl = f"Uses a CTE and SUM() OVER() window function to compute cumulative {metric} on {t_name}."
        else:
            raw_sql = (
                f"WITH aggregated AS (\n"
                f"  SELECT {dim}, SUM({metric}) AS total_{metric}\n"
                f"  FROM {t_name}\n"
                f"  GROUP BY {dim}\n"
                f"), ranked AS (\n"
                f"  SELECT {dim}, total_{metric},\n"
                f"         DENSE_RANK() OVER (ORDER BY total_{metric} DESC) AS rank_position\n"
                f"  FROM aggregated\n"
                f")\n"
                f"SELECT * FROM ranked WHERE rank_position <= {min(row_limit, 25)}"
            )
            pattern = "cte_window_ranking"
            expl = f"Ranks {dim} by total {metric} using a multi-step CTE and DENSE_RANK() window function."

        final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
        return GeneratedSQLResult(sql=final_sql, dialect=dialect, pattern_used=pattern, explanation=expl)

    if any(k in q for k in ("above average", "greater than average", "exceeds average")) and numeric:
        metric = next((m for m in numeric if m.lower() in q), numeric[0])
        cols_sel = ", ".join([c["name"] for c in primary.get("columns", [])[:5]])
        raw_sql = (
            f"SELECT {cols_sel}\n"
            f"FROM {t_name}\n"
            f"WHERE {metric} > (SELECT AVG({metric}) FROM {t_name})\n"
            f"ORDER BY {metric} DESC\n"
            f"LIMIT {row_limit}"
        )
        final_sql = transpile_sql(raw_sql, "sqlite", normalize_dialect(dialect))
        return GeneratedSQLResult(
            sql=final_sql,
            dialect=dialect,
            pattern_used="scalar_subquery",
            explanation=f"Filters {t_name} rows where {metric} exceeds the table-wide average using a subquery.",
        )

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
