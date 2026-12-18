from fastapi import APIRouter, Depends, HTTPException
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
    InvitationAccept,
    InvitationCreate,
    MemberResponse,
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationResponse,
    WorkspaceCreate,
    WorkspaceResponse,
    WorkspaceSettingsUpdate,
)
from app.services.workspace_service import (
    accept_invitation,
    create_department,
    create_invitation,
    create_organization,
    create_workspace,
)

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


@router.get("/current", response_model=WorkspaceResponse)
def get_current_workspace(tenant: TenantContext = Depends(get_tenant_context)):
    """Return active tenant workspace details."""
    return tenant.workspace


@router.patch("/current/settings", response_model=WorkspaceResponse)
def update_workspace_settings(
    payload: WorkspaceSettingsUpdate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """Update active workspace governance and AI settings."""
    ws = tenant.workspace
    if payload.name is not None:
        ws.name = payload.name.strip()
    if payload.default_ai_provider is not None:
        ws.default_ai_provider = payload.default_ai_provider
    if payload.max_query_rows is not None:
        ws.max_query_rows = payload.max_query_rows
    if payload.require_query_approval is not None:
        ws.require_query_approval = payload.require_query_approval
    db.commit()
    db.refresh(ws)
    return ws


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


@router.get("/members", response_model=list[MemberResponse])
def list_members(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List members in the active workspace."""
    rows = db.execute(
        select(WorkspaceMembership, User)
        .join(User, User.id == WorkspaceMembership.user_id)
        .where(WorkspaceMembership.workspace_id == tenant.workspace.id)
    ).all()
    return [
        MemberResponse(
            id=mem.id,
            workspace_id=mem.workspace_id,
            user_id=mem.user_id,
            role=mem.role,
            department_id=mem.department_id,
            email=u.email,
            full_name=u.full_name,
        )
        for mem, u in rows
    ]


@router.patch("/members/{membership_id}", response_model=MemberResponse)
def update_member_role(
    membership_id: str,
    payload: MemberRoleUpdate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """Update a workspace member's role or department."""
    mem = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.id == membership_id,
            WorkspaceMembership.workspace_id == tenant.workspace.id,
        )
    )
    if not mem:
        raise HTTPException(status_code=404, detail="Membership not found")
    mem.role = payload.role
    mem.department_id = payload.department_id
    db.commit()
    db.refresh(mem)
    u = db.get(User, mem.user_id)
    return MemberResponse(
        id=mem.id,
        workspace_id=mem.workspace_id,
        user_id=mem.user_id,
        role=mem.role,
        department_id=mem.department_id,
        email=u.email if u else None,
        full_name=u.full_name if u else None,
    )


@router.post("/invitations", status_code=201)
def invite_member(
    payload: InvitationCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Invite a teammate to the active workspace."""
    inv, raw_token = create_invitation(db, tenant.workspace.id, tenant.user.id, payload.email, payload.role)
    return {"invitation_id": inv.id, "email": inv.email, "role": inv.role, "token": raw_token}


@router.post("/invitations/accept")
def accept_invite(
    payload: InvitationAccept,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Accept a workspace invitation token."""
    mem = accept_invitation(db, current_user, payload.token)
    return {"workspace_id": mem.workspace_id, "role": mem.role}
