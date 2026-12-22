
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Response,
    status,
)
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.db.dependencies import get_db
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.email_verification_token import EmailVerificationToken
from app.models.password_reset_token import PasswordResetToken
from app.schemas.auth import LoginResponse, TokenResponse, UserLogin
from app.schemas.user import UserRegister, UserResponse
from app.services.email_service import (
    send_password_reset_email,
    send_verification_email,
)


router = APIRouter(prefix="/api/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "placementpilot_refresh"


# -------------------------------
# REQUEST MODELS
# -------------------------------

class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20)
    new_password: str = Field(min_length=8, max_length=128)


# -------------------------------
# REFRESH TOKEN COOKIE FUNCTIONS
# -------------------------------

def set_refresh_cookie(response: Response, token: str):
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/api/auth",
    )


def clear_refresh_cookie(response: Response):
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/auth",
        httponly=True,
        secure=settings.REFRESH_TOKEN_COOKIE_SECURE,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
    )


# -------------------------------
# TOKEN CREATION FUNCTIONS
# -------------------------------

def save_refresh_token(db: Session, user_id, raw_token: str):
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    token_record = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=expires_at,
    )

    db.add(token_record)


def create_email_verification_token(db: Session, user_id):
    raw_token = secrets.token_urlsafe(32)

    token_record = EmailVerificationToken(
        user_id=user_id,
        token_hash=hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest(),
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS),
    )

    db.add(token_record)

    return raw_token


# -------------------------------
# USER REGISTRATION
# -------------------------------

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    normalized_email = user_data.email.strip().lower()

    existing_user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(user_data.password),
        role="student",
        is_verified=False,
        is_active=True,
    )

    try:
        db.add(new_user)
        db.flush()

        raw_token = create_email_verification_token(
            db,
            new_user.id,
        )

        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    verification_url = (
        f"{settings.BACKEND_BASE_URL.rstrip('/')}"
        f"/api/auth/verify-email?token={raw_token}"
    )

    try:
        await send_verification_email(
            to_email=new_user.email,
            full_name=new_user.full_name,
            verification_url=verification_url,
        )
    except Exception:
        raise HTTPException(
            status_code=503,
            detail=(
                "Your account was created, but the verification email "
                "could not be sent. Please request another verification email."
            ),
        )

    return new_user


# -------------------------------
# RESEND EMAIL VERIFICATION
# -------------------------------

@router.post("/resend-verification")
async def resend_verification_email(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db),
):
    normalized_email = request.email.strip().lower()

    user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    generic_response = {
        "message": (
            "If an active, unverified account exists for this email, "
            "a verification email will be sent."
        )
    }

    if user is None or not user.is_active or user.is_verified:
        return generic_response

    try:
        raw_token = create_email_verification_token(
            db,
            user.id,
        )

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create a verification link.",
        )

    verification_url = (
        f"{settings.BACKEND_BASE_URL.rstrip('/')}"
        f"/api/auth/verify-email?token={raw_token}"
    )

    try:
        await send_verification_email(
            to_email=user.email,
            full_name=user.full_name,
            verification_url=verification_url,
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again later.",
        )

    return generic_response


# -------------------------------
# VERIFY EMAIL
# -------------------------------

@router.get("/verify-email")
def verify_email(
    token: str,
    db: Session = Depends(get_db),
):
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    token_record = (
        db.query(EmailVerificationToken)
        .filter(EmailVerificationToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )

    if token_record is None or token_record.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used verification link.",
        )

    now = datetime.now(timezone.utc)
    expires_at = token_record.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Verification link has expired.",
        )

    user = (
        db.query(User)
        .filter(User.id == token_record.user_id)
        .first()
    )

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=400,
            detail="User account is unavailable.",
        )

    token_record.used_at = now
    user.is_verified = True

    db.commit()

    return {
        "message": "Email verified successfully. You can now log in."
    }


# -------------------------------
# FORGOT PASSWORD
# -------------------------------

@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    normalized_email = request.email.strip().lower()

    generic_response = {
        "message": (
            "If an eligible account exists for this email, "
            "a password reset link will be sent."
        )
    }

    user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    # Do not reveal whether an email is registered.
    if user is None or not user.is_active or not user.is_verified:
        return generic_response

    now = datetime.now(timezone.utc)

    try:
        # Invalidate previous unused reset tokens.
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update(
            {PasswordResetToken.used_at: now},
            synchronize_session=False,
        )

        # Generate a secure reset token.
        raw_token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        token_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=now + timedelta(
                minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
            ),
        )

        db.add(token_record)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to process the password reset request.",
        )

    reset_url = (
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}"
        f"/reset-password?token={raw_token}"
    )

    try:
        await send_password_reset_email(
            to_email=user.email,
            full_name=user.full_name,
            reset_url=reset_url,
        )

    except Exception:
        # Invalidate the token if the email could not be delivered.
        token_record.used_at = datetime.now(timezone.utc)
        db.commit()

        # Keep the response generic to avoid account enumeration.
        return generic_response

    return generic_response


# -------------------------------
# RESET PASSWORD
# -------------------------------

@router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    # Hash the supplied token before looking it up.
    token_hash = hashlib.sha256(
        request.token.encode("utf-8")
    ).hexdigest()

    # Lock the token record to prevent simultaneous reuse.
    token_record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )

    if token_record is None or token_record.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used password reset link.",
        )

    now = datetime.now(timezone.utc)
    expires_at = token_record.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        token_record.used_at = now
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Password reset link has expired.",
        )

    user = (
        db.query(User)
        .filter(User.id == token_record.user_id)
        .with_for_update()
        .first()
    )

    if user is None or not user.is_active or not user.is_verified:
        raise HTTPException(
            status_code=400,
            detail="User account is unavailable.",
        )

    try:
        # Store the new password using Argon2 hashing.
        user.password_hash = hash_password(request.new_password)

        # Mark this reset token as used.
        token_record.used_at = now

        # Revoke every active refresh-token session.
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        ).update(
            {RefreshToken.revoked_at: now},
            synchronize_session=False,
        )

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reset password. Please try again.",
        )

    # Clear the browser's refresh-token cookie.
    clear_refresh_cookie(response)

    return {
        "message": (
            "Password reset successfully. "
            "Please log in using your new password."
        )
    }


# -------------------------------
# USER LOGIN
# -------------------------------

@router.post("/login", response_model=LoginResponse)
def login_user(
    login_data: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
):
    normalized_email = login_data.email.strip().lower()

    user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if not user or not verify_password(
        login_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is inactive.",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in.",
        )

    access_token = create_access_token(str(user.id))
    raw_refresh_token = create_refresh_token()

    save_refresh_token(db, user.id, raw_refresh_token)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create login session.",
        )

    set_refresh_cookie(response, raw_refresh_token)

    return LoginResponse(
        token=TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
        user={
            "id": str(user.id),
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
        },
    )


# -------------------------------
# GET CURRENT USER
# -------------------------------

@router.get("/me", response_model=UserResponse)
def get_my_account(
    current_user: User = Depends(get_current_user),
):
    return current_user


# -------------------------------
# REFRESH LOGIN SESSION
# -------------------------------

@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    response: Response,
    db: Session = Depends(get_db),
    raw_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if not raw_token:
        raise HTTPException(
            status_code=401,
            detail="Refresh token is missing.",
        )

    token_hash = hash_refresh_token(raw_token)

    token_record = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )

    if token_record is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token.",
        )

    now = datetime.now(timezone.utc)

    if token_record.revoked_at is not None:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == token_record.user_id,
            RefreshToken.revoked_at.is_(None),
        ).update(
            {RefreshToken.revoked_at: now},
            synchronize_session=False,
        )

        db.commit()
        clear_refresh_cookie(response)

        raise HTTPException(
            status_code=401,
            detail="Refresh token reuse detected. Please log in again.",
        )

    expires_at = token_record.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        token_record.revoked_at = now
        db.commit()
        clear_refresh_cookie(response)

        raise HTTPException(
            status_code=401,
            detail="Refresh token has expired. Please log in again.",
        )

    user = (
        db.query(User)
        .filter(User.id == token_record.user_id)
        .first()
    )

    if user is None or not user.is_active or not user.is_verified:
        token_record.revoked_at = now
        db.commit()
        clear_refresh_cookie(response)

        raise HTTPException(
            status_code=401,
            detail="User account is unavailable.",
        )

    new_raw_token = create_refresh_token()
    new_token_hash = hash_refresh_token(new_raw_token)

    token_record.revoked_at = now
    token_record.replaced_by_token_hash = new_token_hash

    save_refresh_token(db, user.id, new_raw_token)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to refresh session.",
        )

    set_refresh_cookie(response, new_raw_token)

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# -------------------------------
# USER LOGOUT
# -------------------------------

@router.post("/logout")
def logout_user(
    response: Response,
    db: Session = Depends(get_db),
    raw_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if raw_token:
        token_hash = hash_refresh_token(raw_token)

        token_record = (
            db.query(RefreshToken)
            .filter(RefreshToken.token_hash == token_hash)
            .first()
        )

        if token_record and token_record.revoked_at is None:
            token_record.revoked_at = datetime.now(timezone.utc)
            db.commit()

    clear_refresh_cookie(response)

    return {"message": "Logged out successfully."}
