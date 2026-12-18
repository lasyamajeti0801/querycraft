from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rbac import ROLE_PERMISSIONS
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AccountUpdateRequest, UserResponse

router = APIRouter(prefix="/account", tags=["Account"])


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: AccountUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update authenticated user's profile and timezone preferences."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.timezone is not None:
        current_user.timezone = payload.timezone.strip()
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/permissions")
def get_my_permissions(current_user: User = Depends(get_current_user)):
    """Return the effective RBAC permissions for the current user."""
    return {
        "role": current_user.role,
        "permissions": sorted(ROLE_PERMISSIONS.get(current_user.role, set())),
    }
