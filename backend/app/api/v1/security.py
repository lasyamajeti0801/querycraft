from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.security import QueryApprovalRequest, SecurityAuditLog
from app.security.complexity import enforce_complexity_and_limit
from app.security.injection_guard import check_sql_injection_and_mutations
from app.security.sql_validator import validate_read_only_sql

router = APIRouter(prefix="/security", tags=["SQL Security"])


class ValidateSQLRequest(BaseModel):
    sql: str
    dialect: str = "sqlite"


class ApprovalDecisionRequest(BaseModel):
    decision: str  # approved | rejected
    note: Optional[str] = None


class ApprovalCreateRequest(BaseModel):
    datasource_id: str
    sql_text: str


@router.post("/validate-sql")
def validate_sql_endpoint(
    payload: ValidateSQLRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Run full AST + injection + complexity security validation on a SQL statement."""
    inj = check_sql_injection_and_mutations(payload.sql)
    if not inj.safe:
        db.add(
            SecurityAuditLog(
                workspace_id=tenant.workspace.id,
                user_id=tenant.user.id,
                event_type="sql.blocked_injection",
                severity="high",
                sql_text=payload.sql,
                reason=inj.reason,
            )
        )
        db.commit()
        return {"allowed": False, "reason": inj.reason}

    ast_res = validate_read_only_sql(payload.sql, dialect=payload.dialect)
    if not ast_res.valid:
        db.add(
            SecurityAuditLog(
                workspace_id=tenant.workspace.id,
                user_id=tenant.user.id,
                event_type="sql.blocked_ast",
                severity="high",
                sql_text=payload.sql,
                reason=ast_res.reason,
            )
        )
        db.commit()
        return {"allowed": False, "reason": ast_res.reason}

    comp = enforce_complexity_and_limit(
        ast_res.normalized_sql, dialect=payload.dialect, max_rows=tenant.workspace.max_query_rows
    )
    if not comp.allowed:
        db.add(
            SecurityAuditLog(
                workspace_id=tenant.workspace.id,
                user_id=tenant.user.id,
                event_type="sql.blocked_complexity",
                severity="medium",
                sql_text=payload.sql,
                reason=comp.reason,
            )
        )
        db.commit()
        return {"allowed": False, "reason": comp.reason}

    return {
        "allowed": True,
        "enforced_sql": comp.enforced_sql,
        "join_count": comp.join_count,
        "subquery_depth": comp.subquery_depth,
    }


@router.post("/approvals", status_code=201)
def submit_approval(
    payload: ApprovalCreateRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Submit a validated query for manager/admin approval."""
    req = QueryApprovalRequest(
        workspace_id=tenant.workspace.id,
        requester_id=tenant.user.id,
        datasource_id=payload.datasource_id,
        sql_text=payload.sql_text,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.get("/approvals")
def list_approvals(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List SQL approval requests in the active workspace."""
    return list(
        db.scalars(
            select(QueryApprovalRequest)
            .where(QueryApprovalRequest.workspace_id == tenant.workspace.id)
            .order_by(QueryApprovalRequest.created_at.desc())
        ).all()
    )


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Approve or reject a pending query approval request."""
    req = db.scalar(
        select(QueryApprovalRequest).where(
            QueryApprovalRequest.id == approval_id,
            QueryApprovalRequest.workspace_id == tenant.workspace.id,
        )
    )
    if not req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if payload.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")
    req.status = payload.decision
    req.reviewed_by = tenant.user.id
    req.review_note = payload.note
    req.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return req


@router.get("/audit-logs")
def list_security_audit_logs(
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """List blocked queries and SQL security audit events for the workspace."""
    return list(
        db.scalars(
            select(SecurityAuditLog)
            .where(SecurityAuditLog.workspace_id == tenant.workspace.id)
            .order_by(SecurityAuditLog.created_at.desc())
            .limit(100)
        ).all()
    )
