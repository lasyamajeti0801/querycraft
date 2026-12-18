import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.datasource import DataSource
from app.models.query_execution import QueryExecution
from app.models.security import SecurityAuditLog
from app.security.column_policy import redact_sensitive_columns
from app.security.db_permissions import enforce_full_security_pipeline
from app.services.query_cache import get_cached_query_result, set_cached_query_result
from app.services.schema_service import get_connector_for_datasource

_CANCELLED_EXECUTIONS: set[str] = set()


def request_query_cancellation(execution_id: str) -> None:
    """Mark an in-flight execution ID as cancelled."""
    _CANCELLED_EXECUTIONS.add(execution_id)


def paginate_rows(rows: list[dict[str, Any]], page: int = 1, page_size: int = 50) -> dict[str, Any]:
    """Slice result rows for paginated API/table consumption."""
    safe_page = max(1, page)
    safe_size = max(1, min(page_size, 500))
    total = len(rows)
    start = (safe_page - 1) * safe_size
    end = start + safe_size
    return {
        "items": rows[start:end],
        "page": safe_page,
        "page_size": safe_size,
        "total_rows": total,
        "total_pages": max(1, (total + safe_size - 1) // safe_size),
    }


async def execute_secure_query(
    db: Session,
    workspace_id: str,
    user_id: str,
    user_role: str,
    datasource: DataSource,
    sql: str,
    max_rows: int = 1000,
    page: int = 1,
    page_size: int = 50,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Validate, cache-check, asynchronously execute, redact, and record a SQL query."""
    settings = get_settings()
    gate = enforce_full_security_pipeline(sql, datasource, max_rows=max_rows)
    if not gate.allowed:
        db.add(
            SecurityAuditLog(
                workspace_id=workspace_id,
                user_id=user_id,
                event_type="query.blocked",
                severity="high",
                sql_text=sql,
                reason=gate.reason,
            )
        )
        db.commit()
        raise ValueError(gate.reason)

    execution = QueryExecution(
        workspace_id=workspace_id,
        user_id=user_id,
        datasource_id=datasource.id,
        sql_text=sql,
        normalized_sql=gate.enforced_sql,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)

    if execution.id in _CANCELLED_EXECUTIONS:
        execution.status = "cancelled"
        execution.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {"execution": execution, "columns": [], "pagination": paginate_rows([], page, page_size), "masked_columns": []}

    if use_cache:
        cached = get_cached_query_result(workspace_id, datasource.id, gate.enforced_sql)
        if cached:
            redacted_rows, masked_cols = redact_sensitive_columns(cached["columns"], cached["rows"], role=user_role)
            execution.status = "completed"
            execution.cache_hit = True
            execution.row_count = len(redacted_rows)
            execution.column_count = len(cached["columns"])
            execution.execution_ms = 0.5
            execution.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(execution)
            return {
                "execution": execution,
                "columns": cached["columns"],
                "pagination": paginate_rows(redacted_rows, page, page_size),
                "masked_columns": masked_cols,
            }

    connector = get_connector_for_datasource(datasource)
    try:
        raw_res = await asyncio.wait_for(
            asyncio.to_thread(
                connector.execute_read_only,
                gate.enforced_sql,
                max_rows,
                settings.sql_timeout_seconds,
            ),
            timeout=settings.sql_timeout_seconds + 1,
        )
    except Exception as exc:
        execution.status = "failed"
        execution.error_message = str(exc)
        execution.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(execution)
        raise RuntimeError(f"Query execution failed: {exc}") from exc

    if execution.id in _CANCELLED_EXECUTIONS:
        execution.status = "cancelled"
        execution.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {"execution": execution, "columns": [], "pagination": paginate_rows([], page, page_size), "masked_columns": []}

    if use_cache:
        set_cached_query_result(
            workspace_id,
            datasource.id,
            gate.enforced_sql,
            {"columns": raw_res["columns"], "rows": raw_res["rows"]},
        )

    redacted_rows, masked_cols = redact_sensitive_columns(raw_res["columns"], raw_res["rows"], role=user_role)
    meta = {
        "columns": raw_res["columns"],
        "masked_columns": masked_cols,
        "execution_ms": raw_res["execution_ms"],
    }
    execution.status = "completed"
    execution.row_count = raw_res["row_count"]
    execution.column_count = len(raw_res["columns"])
    execution.execution_ms = raw_res["execution_ms"]
    execution.result_metadata_json = json.dumps(meta)
    execution.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)

    return {
        "execution": execution,
        "columns": raw_res["columns"],
        "pagination": paginate_rows(redacted_rows, page, page_size),
        "masked_columns": masked_cols,
    }
