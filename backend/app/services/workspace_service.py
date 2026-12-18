import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import generate_opaque_token, hash_opaque_token
from app.models.user import User
from app.models.workspace import (
    Department,
    Organization,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMembership,
)
from app.services.auth_service import record_audit_event


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "workspace"
    return f"{base}-{uuid.uuid4().hex[:6]}"


def create_organization(db: Session, user: User, name: str, plan_tier: str = "enterprise") -> Organization:
    org = Organization(name=name.strip(), slug=_slugify(name), owner_id=user.id, plan_tier=plan_tier)
    db.add(org)
    db.flush()
    record_audit_event(db, action="organization.create", resource_type="organization", user_id=user.id, resource_id=org.id)
    db.commit()
    db.refresh(org)
    return org


def create_workspace(
    db: Session,
    user: User,
    organization_id: str,
    name: str,
    default_ai_provider: str = "fallback",
    max_query_rows: int = 1000,
    require_query_approval: bool = False,
) -> Workspace:
    org = db.get(Organization, organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    ws = Workspace(
        organization_id=organization_id,
        name=name.strip(),
        slug=_slugify(name),
        default_ai_provider=default_ai_provider,
        max_query_rows=max_query_rows,
        require_query_approval=require_query_approval,
    )
    db.add(ws)
    db.flush()

    membership = WorkspaceMembership(workspace_id=ws.id, user_id=user.id, role="admin")
    db.add(membership)
    if not user.default_workspace_id:
        user.default_workspace_id = ws.id
    record_audit_event(
        db, action="workspace.create", resource_type="workspace", user_id=user.id, workspace_id=ws.id, resource_id=ws.id
    )
    db.commit()
    db.refresh(ws)
    return ws


def create_department(db: Session, workspace_id: str, name: str, description: str | None = None) -> Department:
    existing = db.scalar(
        select(Department).where(Department.workspace_id == workspace_id, Department.name == name.strip())
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department already exists")
    dept = Department(workspace_id=workspace_id, name=name.strip(), description=description)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


def create_invitation(db: Session, workspace_id: str, invited_by: str, email: str, role: str) -> tuple[WorkspaceInvitation, str]:
    raw_token, token_hash = generate_opaque_token()
    inv = WorkspaceInvitation(
        workspace_id=workspace_id,
        email=email.strip().lower(),
        role=role,
        token_hash=token_hash,
        invited_by=invited_by,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(inv)
    record_audit_event(
        db, action="workspace.invite", resource_type="invitation", user_id=invited_by, workspace_id=workspace_id
    )
    db.commit()
    db.refresh(inv)
    return inv, raw_token


def accept_invitation(db: Session, user: User, raw_token: str) -> WorkspaceMembership:
    token_hash = hash_opaque_token(raw_token)
    inv = db.scalar(select(WorkspaceInvitation).where(WorkspaceInvitation.token_hash == token_hash))
    if not inv or inv.accepted:
        raise HTTPException(status_code=400, detail="Invalid or already accepted invitation")
    exp = inv.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invitation expired")
    if inv.email != user.email.lower():
        raise HTTPException(status_code=403, detail="Invitation email does not match authenticated user")

    existing = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == inv.workspace_id,
            WorkspaceMembership.user_id == user.id,
        )
    )
    if existing:
        inv.accepted = True
        db.commit()
        return existing

    mem = WorkspaceMembership(workspace_id=inv.workspace_id, user_id=user.id, role=inv.role)
    inv.accepted = True
    if not user.default_workspace_id:
        user.default_workspace_id = inv.workspace_id
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return mem
