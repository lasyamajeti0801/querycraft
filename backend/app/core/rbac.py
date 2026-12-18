from typing import Iterable

from fastapi import Depends, HTTPException, status

from app.core.deps import get_current_user
from app.models.user import User

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "queries:read",
        "queries:execute",
        "datasources:manage",
        "datasets:manage",
        "dashboards:manage",
        "reports:export",
        "security:approve",
        "workspaces:manage",
        "admin:manage",
    },
    "manager": {
        "queries:read",
        "queries:execute",
        "datasources:manage",
        "datasets:manage",
        "dashboards:manage",
        "reports:export",
        "security:approve",
        "workspaces:manage",
    },
    "analyst": {
        "queries:read",
        "queries:execute",
        "datasets:manage",
        "dashboards:manage",
        "reports:export",
    },
    "viewer": {
        "queries:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    """Check whether a role grants a given RBAC permission."""
    return permission in ROLE_PERMISSIONS.get(role, set())


def require_roles(allowed_roles: Iterable[str]):
    """FastAPI dependency restricting access to specified roles."""
    allowed = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks required authorization",
            )
        return current_user

    return _checker


def require_permission(permission: str):
    """FastAPI dependency enforcing granular RBAC permission."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if not has_permission(current_user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission}",
            )
        return current_user

    return _checker
