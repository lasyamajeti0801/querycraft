import re
import sqlglot

from app.sql.transpiler import normalize_dialect


def correct_sql_from_error(sql: str, error_message: str, dialect: str = "sqlite") -> tuple[str, str]:
    """Attempt deterministic syntax and identifier repair based on parser/DB error messages."""
    fixed = sql.strip()
    notes: list[str] = []

    # Remove markdown code fences if present
    if "```" in fixed:
        fixed = re.sub(r"```(?:sql)?\s*", "", fixed, flags=re.IGNORECASE).replace("```", "").strip()
        notes.append("Removed markdown code fences")

    # Replace dialect-incompatible TOP N if targeting non-tsql
    norm = normalize_dialect(dialect)
    if norm != "tsql":
        m_top = re.match(r"^SELECT\s+TOP\s+(\d+)\s+(.+)$", fixed, flags=re.IGNORECASE | re.DOTALL)
        if m_top:
            n_val, rest = m_top.group(1), m_top.group(2)
            fixed = f"SELECT {rest.rstrip(';')} LIMIT {n_val};"
            notes.append(f"Converted T-SQL TOP {n_val} to LIMIT {n_val}")

    # Attempt SQLGlot re-parse & pretty normalization
    try:
        fixed = ";\n".join(sqlglot.transpile(fixed, read=norm, write=norm, pretty=True)) + ";"
        notes.append(f"Normalized syntax for {norm} dialect")
    except Exception:
        if "trailing" in error_message.lower() or fixed.endswith(","):
            fixed = fixed.rstrip(",")
            notes.append("Trimmed trailing comma")

    return fixed, "; ".join(notes) or "Applied syntax normalization"
