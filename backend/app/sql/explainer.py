import sqlglot
from sqlglot import exp


def explain_sql_query(sql: str, dialect: str = "sqlite") -> dict:
    """Parse SQL AST using SQLGlot and produce a structured human-readable explanation."""
    try:
        parsed = sqlglot.parse_one(sql, read=dialect)
    except Exception as exc:
        return {"summary": f"Could not parse SQL: {exc}", "clauses": []}

    tables = [t.name for t in parsed.find_all(exp.Table) if t.name]
    joins = [j.name or "JOIN" for j in parsed.find_all(exp.Join)]
    ctes = [c.alias_or_name for c in parsed.find_all(exp.CTE)]
    has_group = parsed.find(exp.Group) is not None
    has_window = parsed.find(exp.Window) is not None
    has_subquery = parsed.find(exp.Subquery) is not None
    limit_node = parsed.find(exp.Limit)

    clauses: list[str] = []
    if ctes:
        clauses.append(f"Defines Common Table Expression(s): {', '.join(ctes)}")
    if tables:
        clauses.append(f"Reads from table(s): {', '.join(dict.fromkeys(tables))}")
    if joins:
        clauses.append(f"Performs {len(joins)} JOIN operation(s)")
    if has_group:
        clauses.append("Groups and aggregates records via GROUP BY")
    if has_window:
        clauses.append("Evaluates analytical window functions (OVER)")
    if has_subquery:
        clauses.append("Evaluates nested subquery predicates")
    if limit_node:
        clauses.append(f"Restricts output size with {limit_node.sql(dialect=dialect)}")

    summary = " -> ".join(clauses) if clauses else "Executes a read-only SELECT query."
    return {"summary": summary, "clauses": clauses, "tables": list(dict.fromkeys(tables))}
