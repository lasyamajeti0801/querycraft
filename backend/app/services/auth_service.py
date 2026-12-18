from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_mfa_secret,
    generate_opaque_token,
    get_mfa_provisioning_uri,
    hash_opaque_token,
    hash_password,
    verify_mfa_code,
    verify_password,
)
from app.models.user import AuditEvent, User, UserSession, VerificationToken


def record_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    user_id: Optional[str] = None,
    workspace_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[str] = None,
) -> None:
    """Persist an immutable audit log entry."""
    event = AuditEvent(
        action=action,
        resource_type=resource_type,
        user_id=user_id,
        workspace_id=workspace_id,
        resource_id=resource_id,
        ip_address=ip_address,
        details=details,
    )
    db.add(event)


def register_user(db: Session, email: str, full_name: str, password: str, ip: Optional[str] = None):
    """Register a new user account and generate an email verification token."""
    normalized_email = email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user_count = db.query(User).count()
    role = "admin" if user_count == 0 else "analyst"

    user = User(
        email=normalized_email,
        full_name=full_name.strip(),
        hashed_password=hash_password(password),
        role=role,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    raw_token, token_hash = generate_opaque_token()
    ver_token = VerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        purpose="email_verify",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(ver_token)
    record_audit_event(
        db, action="user.register", resource_type="user", user_id=user.id, resource_id=user.id, ip_address=ip
    )
    db.commit()
    db.refresh(user)
    return user, raw_token


def verify_email_token(db: Session, raw_token: str) -> User:
    """Validate an email verification token and mark user verified."""
    token_hash = hash_opaque_token(raw_token)
    record = db.scalar(
        select(VerificationToken).where(
            VerificationToken.token_hash == token_hash,
            VerificationToken.purpose == "email_verify",
        )
    )
    now = datetime.now(timezone.utc)
    if not record or record.used:
        raise HTTPException(status_code=400, detail="Invalid or already used verification token")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Verification token expired")

    user = db.get(User, record.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    record.used = True
    user.is_verified = True
    record_audit_event(db, action="user.verify_email", resource_type="user", user_id=user.id, resource_id=user.id)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    mfa_code: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> dict:
    """Authenticate credentials (+ optional TOTP MFA) and issue JWT + refresh session."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not verify_password(password, user.hashed_password):
        record_audit_event(
            db, action="user.login_failed", resource_type="user", ip_address=ip_address, details=normalized_email
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    if user.mfa_enabled:
        if not mfa_code:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MFA code required")
        if not user.mfa_secret or not verify_mfa_code(user.mfa_secret, mfa_code):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code")

    settings = get_settings()
    access_token = create_access_token(subject=user.id, role=user.role)
    refresh_token, jti, expires_at = create_refresh_token(subject=user.id)

    session = UserSession(
        user_id=user.id,
        refresh_token_jti=jti,
        ip_address=ip_address,
        user_agent=(user_agent or "")[:255],
        expires_at=expires_at,
    )
    db.add(session)
    record_audit_event(
        db, action="user.login", resource_type="user", user_id=user.id, resource_id=user.id, ip_address=ip_address
    )
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": user,
    }


def rotate_refresh_token(db: Session, refresh_token: str, ip_address: Optional[str] = None) -> dict:
    """Validate and rotate a refresh token, revoking the previous session JTI."""
    try:
        payload = decode_token(refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    jti = payload.get("jti")
    user_id = payload.get("sub")
    session = db.scalar(select(UserSession).where(UserSession.refresh_token_jti == jti))
    if not session or session.revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked or not found")

    exp = session.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session expired")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")

    session.revoked = True
    settings = get_settings()
    new_access = create_access_token(subject=user.id, role=user.role)
    new_refresh, new_jti, new_exp = create_refresh_token(subject=user.id)
    new_session = UserSession(
        user_id=user.id,
        refresh_token_jti=new_jti,
        ip_address=ip_address,
        user_agent=session.user_agent,
        expires_at=new_exp,
    )
    db.add(new_session)
    db.commit()

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": user,
    }


def revoke_session_by_token(db: Session, refresh_token: str, user_id: str) -> None:
    """Revoke the session associated with the provided refresh token."""
    try:
        payload = decode_token(refresh_token)
    except ValueError:
        return
    jti = payload.get("jti")
    session = db.scalar(
        select(UserSession).where(UserSession.refresh_token_jti == jti, UserSession.user_id == user_id)
    )
    if session:
        session.revoked = True
        record_audit_event(db, action="user.logout", resource_type="session", user_id=user_id, resource_id=session.id)
        db.commit()


def create_password_reset(db: Session, email: str) -> Optional[str]:
    """Create a short-lived password reset token if the user exists."""
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not user:
        return None
    raw_token, token_hash = generate_opaque_token()
    token = VerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        purpose="password_reset",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db.add(token)
    record_audit_event(db, action="user.password_reset_request", resource_type="user", user_id=user.id)
    db.commit()
    return raw_token


def confirm_password_reset(db: Session, raw_token: str, new_password: str) -> None:
    """Consume password reset token, update password, and revoke active sessions."""
    token_hash = hash_opaque_token(raw_token)
    record = db.scalar(
        select(VerificationToken).where(
            VerificationToken.token_hash == token_hash,
            VerificationToken.purpose == "password_reset",
        )
    )
    now = datetime.now(timezone.utc)
    if not record or record.used:
        raise HTTPException(status_code=400, detail="Invalid or used reset token")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Reset token expired")

    user = db.get(User, record.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    record.used = True
    user.hashed_password = hash_password(new_password)
    # Revoke all active sessions on password reset
    sessions = db.scalars(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked == False)).all()  # noqa: E712
    for s in sessions:
        s.revoked = True
    record_audit_event(db, action="user.password_reset_confirm", resource_type="user", user_id=user.id)
    db.commit()


def setup_mfa_for_user(db: Session, user: User) -> dict:
    """Generate and persist a pending TOTP secret for MFA enrollment."""
    secret = generate_mfa_secret()
    user.mfa_secret = secret
    db.commit()
    return {"secret": secret, "provisioning_uri": get_mfa_provisioning_uri(secret, user.email)}


def enable_mfa_for_user(db: Session, user: User, code: str) -> User:
    """Verify initial TOTP code and activate MFA on the user account."""
    if not user.mfa_secret or not verify_mfa_code(user.mfa_secret, code):
        raise HTTPException(status_code=400, detail="Invalid TOTP verification code")
    user.mfa_enabled = True
    record_audit_event(db, action="user.mfa_enabled", resource_type="user", user_id=user.id)
    db.commit()
    db.refresh(user)
    return user


def disable_mfa_for_user(db: Session, user: User, code: str) -> User:
    """Verify current TOTP code and disable MFA."""
    if not user.mfa_enabled or not user.mfa_secret or not verify_mfa_code(user.mfa_secret, code):
        raise HTTPException(status_code=400, detail="Invalid MFA code")
    user.mfa_enabled = False
    user.mfa_secret = None
    record_audit_event(db, action="user.mfa_disabled", resource_type="user", user_id=user.id)
    db.commit()
    db.refresh(user)
    return user
