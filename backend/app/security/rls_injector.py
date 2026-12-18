"""Row-Level Security (RLS) SQL predicate injector (pending tenant column mapping config)."""
import sqlglot
from sqlglot import exp


def inject_tenant_rls_predicate(sql: str, workspace_id: str, column: str = "workspace_id") -> str:
    parsed = sqlglot.parse_one(sql)
    if isinstance(parsed, exp.Select):
        parsed = parsed.where(f"{column} = '{workspace_id}'")
    return parsed.sql()
