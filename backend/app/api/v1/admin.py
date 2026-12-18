import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rbac import ROLE_PERMISSIONS, require_roles
from app.db.session import get_db
from app.models.admin import SystemSetting
from app.models.datasource import DataSource
from app.models.user import AuditEvent, User
from app.models.workspace import Organization
from app.schemas.auth import UserResponse
from app.services.telemetry_service import summarize_ai_usage

router = APIRouter(prefix="/admin", tags=["Enterprise Administration"])


class AdminUserRoleUpdate(BaseModel):
    role: str
    is_active: bool | None = None


class SystemSettingUpdate(BaseModel):
    key: str
    value: dict | str | int | bool
    description: str | None = None


@router.get("/users", response_model=list[UserResponse])
def list_all_users(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """List all users across the enterprise deployment (admin only)."""
    return list(db.scalars(select(User).order_by(User.created_at.desc())).all())


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user_role_or_status(
    user_id: str,
    payload: AdminUserRoleUpdate,
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """Update a user's global role or active status."""
    if payload.role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail="Unsupported role")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/organizations")
def list_all_organizations(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """List all enterprise organizations."""
    return list(db.scalars(select(Organization).order_by(Organization.created_at.desc())).all())


@router.get("/roles")
def list_roles(_admin: User = Depends(require_roles(["admin", "manager"]))):
    """Return configured RBAC roles and permissions."""
    return {role: sorted(perms) for role, perms in ROLE_PERMISSIONS.items()}


@router.get("/datasources")
def list_all_datasources(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """List all connected data sources across workspaces for governance oversight."""
    rows = db.scalars(select(DataSource).order_by(DataSource.created_at.desc())).all()
    return [
        {
            "id": d.id,
            "workspace_id": d.workspace_id,
            "name": d.name,
            "db_type": d.db_type,
            "health_status": d.health_status,
            "read_only_enforced": d.read_only_enforced,
        }
        for d in rows
    ]


@router.get("/ai-usage")
def get_ai_usage(
    workspace_id: str | None = None,
    _admin: User = Depends(require_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Return aggregated AI requests and token consumption."""
    return summarize_ai_usage(db, workspace_id=workspace_id)


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 100,
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """Query global platform audit logs."""
    return list(
        db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(min(limit, 500))).all()
    )


@router.put("/settings")
def upsert_system_setting(
    payload: SystemSettingUpdate,
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """Create or update a platform-wide application setting."""
    setting = db.get(SystemSetting, payload.key)
    serialized = json.dumps(payload.value)
    if setting:
        setting.value_json = serialized
        if payload.description is not None:
            setting.description = payload.description
    else:
        setting = SystemSetting(key=payload.key, value_json=serialized, description=payload.description)
        db.add(setting)
    db.commit()
    return {"key": setting.key, "value": payload.value, "description": setting.description}


@router.get("/settings")
def list_system_settings(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    """List global application settings."""
    rows = db.scalars(select(SystemSetting)).all()
    return [
        {"key": r.key, "value": json.loads(r.value_json), "description": r.description}
        for r in rows
    ]
