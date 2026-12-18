"""Automated PII column scanner for connected schemas (pending compliance policy sign-off)."""
from app.security.column_policy import is_sensitive_column


def scan_schema_for_pii(tables: list[dict]) -> list[dict]:
    findings = []
    for t in tables:
        flagged = [c["name"] for c in t.get("columns", []) if is_sensitive_column(c["name"])]
        if flagged:
            findings.append({"table": t["name"], "sensitive_columns": flagged})
    return findings
