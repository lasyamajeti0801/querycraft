from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.nlp_engine import interpret_natural_language
from app.ai.prompt_guard import inspect_prompt_safety
from app.ai.schema_linker import link_schema_to_question
from app.core.tenant import TenantContext, get_tenant_context
from app.db.session import get_db
from app.models.datasource import DataSource
from app.schemas.sql_gen import (
    CorrectSQLRequest,
    ExplainSQLRequest,
    GenerateSQLRequest,
    TranspileSQLRequest,
)
from app.services.schema_service import discover_and_cache_schema
from app.sql.corrector import correct_sql_from_error
from app.sql.explainer import explain_sql_query
from app.sql.generator import generate_sql_from_nl
from app.sql.transpiler import transpile_sql

router = APIRouter(prefix="/sql", tags=["Text-to-SQL Engine"])


@router.post("/generate")
def generate_sql(
    payload: GenerateSQLRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Convert natural language question into dialect-specific SQL."""
    safety = inspect_prompt_safety(payload.question)
    if not safety.safe:
        raise HTTPException(status_code=400, detail=safety.reason)

    tables: list[dict] = []
    dialect = payload.target_dialect
    if payload.datasource_id:
        ds = db.scalar(
            select(DataSource).where(
                DataSource.id == payload.datasource_id,
                DataSource.workspace_id == tenant.workspace.id,
            )
        )
        if not ds:
            raise HTTPException(status_code=404, detail="Data source not found")
        dialect = payload.target_dialect or ds.db_type
        try:
            tables = discover_and_cache_schema(db, ds)
        except Exception:
            tables = []

    interp = interpret_natural_language(safety.sanitized_text, [t["name"] for t in tables])
    linked = link_schema_to_question(safety.sanitized_text, tables)
    result = generate_sql_from_nl(
        safety.sanitized_text,
        linked.tables,
        dialect=dialect,
        limit=payload.limit or interp.limit,
    )
    return {
        "sql": result.sql,
        "dialect": result.dialect,
        "pattern_used": result.pattern_used,
        "explanation": result.explanation,
        "matched_tables": linked.matched_tables,
    }


@router.post("/transpile")
def transpile_query(payload: TranspileSQLRequest, _tenant: TenantContext = Depends(get_tenant_context)):
    """Transpile SQL between PostgreSQL, MySQL, SQLite, and T-SQL dialects."""
    try:
        out = transpile_sql(payload.sql, payload.source_dialect, payload.target_dialect)
        return {"sql": out, "source_dialect": payload.source_dialect, "target_dialect": payload.target_dialect}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Transpilation failed: {exc}") from exc


@router.post("/explain")
def explain_query(payload: ExplainSQLRequest, _tenant: TenantContext = Depends(get_tenant_context)):
    """Explain the clauses and tables referenced by a SQL query."""
    return explain_sql_query(payload.sql, dialect=payload.dialect)


@router.post("/correct")
def correct_query(payload: CorrectSQLRequest, _tenant: TenantContext = Depends(get_tenant_context)):
    """Attempt automated SQL syntax repair given an error message."""
    fixed, notes = correct_sql_from_error(payload.sql, payload.error_message, dialect=payload.dialect)
    return {"corrected_sql": fixed, "notes": notes}
