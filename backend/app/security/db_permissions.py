from dataclasses import dataclass

from app.models.datasource import DataSource
from app.security.complexity import enforce_complexity_and_limit
from app.security.injection_guard import check_sql_injection_and_mutations
from app.security.sql_validator import validate_read_only_sql


@dataclass
class SecurityGateDecision:
    allowed: bool
    enforced_sql: str
    reason: str = ""
    read_only_db_enforced: bool = True


def enforce_full_security_pipeline(
    sql: str,
    datasource: DataSource,
    max_rows: int = 1000,
) -> SecurityGateDecision:
    """Apply deterministic non-AI security pipeline + verify DB-level read-only policy."""
    if not datasource.read_only_enforced:
        return SecurityGateDecision(
            allowed=False,
            enforced_sql=sql,
            reason="Data source must have database-level read-only enforcement enabled",
            read_only_db_enforced=False,
        )

    inj = check_sql_injection_and_mutations(sql)
    if not inj.safe:
        return SecurityGateDecision(allowed=False, enforced_sql=sql, reason=inj.reason)

    ast_res = validate_read_only_sql(sql, dialect=datasource.db_type)
    if not ast_res.valid:
        return SecurityGateDecision(allowed=False, enforced_sql=sql, reason=ast_res.reason)

    comp = enforce_complexity_and_limit(ast_res.normalized_sql, dialect=datasource.db_type, max_rows=max_rows)
    if not comp.allowed:
        return SecurityGateDecision(allowed=False, enforced_sql=sql, reason=comp.reason)

    return SecurityGateDecision(allowed=True, enforced_sql=comp.enforced_sql)
