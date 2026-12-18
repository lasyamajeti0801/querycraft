from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.datasource import DataSource
from app.models.query_execution import QueryExecution
from app.schemas.query import (
    ExecuteQueryRequest,
    ExecuteQueryResponse,
    ExplainPlanRequest,
    QueryExecutionResponse,
)
from app.services.query_cache import invalidate_datasource_cache
from app.services.query_executor import execute_secure_query, request_query_cancellation
from app.services.query_plan import get_query_execution_plan

router = APIRouter(prefix="/queries", tags=["Query Execution"])


@router.post("/execute", response_model=ExecuteQueryResponse)
async def run_query(
    payload: ExecuteQueryRequest,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Execute a security-validated read-only SQL query asynchronously with pagination & caching."""
    ds = db.scalar(
        select(DataSource).where(
            DataSource.id == payload.datasource_id,
            DataSource.workspace_id == tenant.workspace.id,
        )
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")

    try:
        res = await execute_secure_query(
            db=db,
            workspace_id=tenant.workspace.id,
            user_id=tenant.user.id,
            user_role=tenant.role,
            datasource=ds,
            sql=payload.sql,
            max_rows=tenant.workspace.max_query_rows,
            page=payload.page,
            page_size=payload.page_size,
            use_cache=payload.use_cache,
        )
        return res
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/explain")
def explain_execution_plan(
    payload: ExplainPlanRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Inspect database EXPLAIN execution plan for a query."""
    ds = db.scalar(
        select(DataSource).where(
            DataSource.id == payload.datasource_id,
            DataSource.workspace_id == tenant.workspace.id,
        )
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")
    try:
        return get_query_execution_plan(ds, payload.sql)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"EXPLAIN failed: {exc}") from exc


@router.post("/{execution_id}/cancel")
def cancel_query(
    execution_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Request cancellation for a running query execution."""
    exec_rec = db.scalar(
        select(QueryExecution).where(
            QueryExecution.id == execution_id,
            QueryExecution.workspace_id == tenant.workspace.id,
        )
    )
    if not exec_rec:
        raise HTTPException(status_code=404, detail="Execution not found")
    request_query_cancellation(execution_id)
    if exec_rec.status in {"queued", "running"}:
        exec_rec.status = "cancelled"
        db.commit()
    return {"id": exec_rec.id, "status": exec_rec.status}


@router.get("/history", response_model=list[QueryExecutionResponse])
def query_history(
    limit: int = 50,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """List workspace query execution history and performance metrics."""
    return list(
        db.scalars(
            select(QueryExecution)
            .where(QueryExecution.workspace_id == tenant.workspace.id)
            .order_by(QueryExecution.created_at.desc())
            .limit(min(limit, 200))
        ).all()
    )


@router.get("/{execution_id}", response_model=QueryExecutionResponse)
def get_execution_status(
    execution_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Get execution status and result metadata for a single query run."""
    exec_rec = db.scalar(
        select(QueryExecution).where(
            QueryExecution.id == execution_id,
            QueryExecution.workspace_id == tenant.workspace.id,
        )
    )
    if not exec_rec:
        raise HTTPException(status_code=404, detail="Execution not found")
    return exec_rec


@router.delete("/cache/{datasource_id}")
def clear_datasource_cache(
    datasource_id: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
):
    """Invalidate cached query results for a data source."""
    removed = invalidate_datasource_cache(tenant.workspace.id, datasource_id)
    return {"invalidated_keys": removed}
