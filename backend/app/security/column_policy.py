import re
from typing import Any

SENSITIVE_COLUMN_PATTERNS = [
    r"password",
    r"secret",
    r"token",
    r"api_key",
    r"ssn",
    r"social_security",
    r"credit_card",
    r"card_number",
    r"cvv",
    r"salary",
    r"tax_id",
]


def is_sensitive_column(column_name: str, custom_blocked: list[str] | None = None) -> bool:
    """Detect whether a column name matches sensitive/PII security policies."""
    lowered = column_name.lower()
    if custom_blocked and lowered in {c.lower() for c in custom_blocked}:
        return True
    return any(re.search(pat, lowered) for pat in SENSITIVE_COLUMN_PATTERNS)


def redact_sensitive_columns(
    columns: list[str],
    rows: list[dict[str, Any]],
    role: str = "analyst",
    custom_blocked: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Mask sensitive column values for non-admin roles and return masked column names."""
    if role == "admin":
        return rows, []

    sensitive_cols = [c for c in columns if is_sensitive_column(c, custom_blocked)]
    if not sensitive_cols:
        return rows, []

    masked_rows: list[dict[str, Any]] = []
    for row in rows:
        copy = dict(row)
        for col in sensitive_cols:
            if col in copy and copy[col] is not None:
                copy[col] = "***REDACTED***"
        masked_rows.append(copy)
    return masked_rows, sensitive_cols
