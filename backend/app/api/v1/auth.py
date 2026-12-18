from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.auth_service import authenticate_user, register_user, verify_email_token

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
