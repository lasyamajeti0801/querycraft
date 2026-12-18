from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import Department, Organization, Workspace, WorkspaceMembership
from app.schemas.workspace import (
    DepartmentCreate,
    DepartmentResponse,
    OrganizationCreate,
    OrganizationResponse,
    WorkspaceCreate,
    WorkspaceResponse,
)
from app.services.workspace_service import create_department, create_organization, create_workspace

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


@router.post("/organizations", response_model=OrganizationResponse, status_code=201)
def create_org(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new enterprise organization."""
    return create_organization(db, current_user, payload.name, payload.plan_tier)


@router.get("/organizations", response_model=list[OrganizationResponse])
def list_orgs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List organizations owned by the authenticated user."""
    return list(db.scalars(select(Organization).where(Organization.owner_id == current_user.id)).all())


@router.post("", response_model=WorkspaceResponse, status_code=201)
def create_ws(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new tenant-isolated workspace within an organization."""
    return create_workspace(
        db,
        current_user,
        payload.organization_id,
        payload.name,
        payload.default_ai_provider,
        payload.max_query_rows,
        payload.require_query_approval,
    )


@router.get("", response_model=list[WorkspaceResponse])
def list_my_workspaces(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all workspaces the current user belongs to."""
    stmt = (
        select(Workspace)
        .join(WorkspaceMembership, WorkspaceMembership.workspace_id == Workspace.id)
        .where(WorkspaceMembership.user_id == current_user.id)
    )
    return list(db.scalars(stmt).all())


@router.post("/departments", response_model=DepartmentResponse, status_code=201)
def add_department(
    payload: DepartmentCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Create a department inside the active workspace."""
    return create_department(db, tenant.workspace.id, payload.name, payload.description)


@router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List departments scoped to the active workspace."""
    return list(
        db.scalars(select(Department).where(Department.workspace_id == tenant.workspace.id)).all()
    )
