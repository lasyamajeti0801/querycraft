from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User, UserSession
from app.schemas.auth import (
    LoginRequest,
    MfaVerifyRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    SessionResponse,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.auth_service import (
    authenticate_user,
    confirm_password_reset,
    create_password_reset,
    disable_mfa_for_user,
    enable_mfa_for_user,
    register_user,
    revoke_session_by_token,
    rotate_refresh_token,
    setup_mfa_for_user,
    verify_email_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """Register a new user account and return an email verification token."""
    ip = request.client.host if request.client else None
    user, raw_token = register_user(db, payload.email, payload.full_name, payload.password, ip=ip)
    return RegisterResponse(user=UserResponse.model_validate(user), verification_token=raw_token)


@router.post("/verify-email", response_model=UserResponse)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    """Verify user email address using single-use token."""
    return verify_email_token(db, payload.token)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate user credentials and return JWT access & refresh tokens."""
    ip = request.client.host if request.client else None
    ua = request.headers.get("User-Agent")
    return authenticate_user(db, payload.email, payload.password, payload.mfa_code, ip_address=ip, user_agent=ua)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshTokenRequest, request: Request, db: Session = Depends(get_db)):
    """Rotate a valid refresh token and issue a fresh token pair."""
    ip = request.client.host if request.client else None
    return rotate_refresh_token(db, payload.refresh_token, ip_address=ip)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    payload: RefreshTokenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the current refresh session."""
    revoke_session_by_token(db, payload.refresh_token, current_user.id)


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all authentication sessions for the current user."""
    sessions = db.scalars(
        select(UserSession).where(UserSession.user_id == current_user.id).order_by(UserSession.created_at.desc())
    ).all()
    return list(sessions)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke a specific session belonging to the current user."""
    session = db.scalar(
        select(UserSession).where(UserSession.id == session_id, UserSession.user_id == current_user.id)
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.revoked = True
    db.commit()


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    """Request a password reset token for an account."""
    token = create_password_reset(db, payload.email)
    return {
        "message": "If an account exists for that email, reset instructions have been issued.",
        "reset_token": token,
    }


@router.post("/password-reset/confirm")
def confirm_reset(payload: PasswordResetConfirmRequest, db: Session = Depends(get_db)):
    """Confirm password reset with single-use token."""
    confirm_password_reset(db, payload.token, payload.new_password)
    return {"message": "Password reset successful"}


@router.post("/mfa/setup")
def mfa_setup(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Generate a TOTP MFA secret and provisioning URI."""
    return setup_mfa_for_user(db, current_user)


@router.post("/mfa/enable", response_model=UserResponse)
def mfa_enable(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Verify TOTP code and enable MFA."""
    return enable_mfa_for_user(db, current_user, payload.code)


@router.post("/mfa/disable", response_model=UserResponse)
def mfa_disable(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Verify TOTP code and disable MFA."""
    return disable_mfa_for_user(db, current_user, payload.code)
