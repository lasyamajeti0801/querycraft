import re
from dataclasses import dataclass

DANGEROUS_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|EXEC|EXECUTE|MERGE|REPLACE|ATTACH|DETACH|VACUUM|PRAGMA\s+writable_schema|INTO\s+OUTFILE|LOAD_FILE|XP_CMDSHELL)\b",
    re.IGNORECASE,
)

TAUTOLOGY_OR_STACK_PATTERNS = [
    r";\s*\w+",  # stacked queries after semicolon
    r"\bUNION\s+ALL\s+SELECT\s+NULL\b",
    r"\bSLEEP\s*\(",
    r"\bPG_SLEEP\s*\(",
    r"\bWAITFOR\s+DELAY\b",
    r"\bBENCHMARK\s*\(",
]


@dataclass
class InjectionCheckResult:
    safe: bool
    reason: str = ""


def check_sql_injection_and_mutations(sql: str) -> InjectionCheckResult:
    """Defense-in-depth check blocking DDL/DML keywords, stacked queries, and time-based SQLi."""
    cleaned = sql.strip()
    if not cleaned:
        return InjectionCheckResult(safe=False, reason="Empty SQL input")

    # Strip trailing single semicolon before checking stacked statements
    body = cleaned[:-1].strip() if cleaned.endswith(";") else cleaned
    if ";" in body:
        return InjectionCheckResult(safe=False, reason="Stacked SQL statements (semicolon) are blocked")

    m_kw = DANGEROUS_KEYWORDS.search(body)
    if m_kw:
        return InjectionCheckResult(
            safe=False,
            reason=f"Blocked mutating or privileged SQL keyword: {m_kw.group(1).upper()}",
        )

    for pat in TAUTOLOGY_OR_STACK_PATTERNS:
        if re.search(pat, body, flags=re.IGNORECASE):
            return InjectionCheckResult(safe=False, reason="Suspicious SQL injection signature detected")

    return InjectionCheckResult(safe=True)
