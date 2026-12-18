from dataclasses import dataclass
from typing import Iterable, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMembership


@dataclass
class TenantContext:
    """Resolved tenant isolation boundary for the current request."""

    user: User
    workspace: Workspace
    membership: WorkspaceMembership
    role: str


def get_tenant_context(
    x_workspace_id: Optional[str] = Header(default=None, alias="X-Workspace-Id"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TenantContext:
    """Enforce workspace membership and tenant boundary on every tenant-scoped endpoint."""
    workspace_id = x_workspace_id or current_user.default_workspace_id
    if not workspace_id:
        # Fall back to user's first membership if available
        first_mem = db.scalar(
            select(WorkspaceMembership).where(WorkspaceMembership.user_id == current_user.id)
        )
        if not first_mem:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Workspace context required (pass X-Workspace-Id header or join a workspace)",
            )
        workspace_id = first_mem.workspace_id

    membership = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == workspace_id,
            WorkspaceMembership.user_id == current_user.id,
        )
    )
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: user does not belong to requested workspace",
        )

    workspace = db.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    return TenantContext(
        user=current_user,
        workspace=workspace,
        membership=membership,
        role=membership.role,
    )


def require_workspace_roles(allowed_roles: Iterable[str]):
    """Require specific workspace membership role within the active tenant."""
    allowed = set(allowed_roles)

    def _checker(tenant: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if tenant.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Workspace role '{tenant.role}' lacks permission for this action",
            )
        return tenant

    return _checker
