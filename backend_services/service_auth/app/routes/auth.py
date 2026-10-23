# Microservice Module: auth.py
"""Authentication endpoints — contract with the mobile app.

Response bodies use camelCase (see ``app/routes/schemas.py``) and every
error body is ``{"code", "message"}`` (see ``app/core/errors.py``).

Rules applied here:
- Only endpoints that require an *access token* answer 401. Failures of
  /auth/refresh and /auth/reset-password answer 400 so the mobile axios
  interceptor never enters a refresh retry loop.
- Register + verify-otp(signup) implement the email-verification gate.
- OTP: 6 digits, TTL 5 min, max 3 wrong attempts, 60 s resend cooldown.
- Refresh tokens rotate; password reset revokes every active session.
"""
from __future__ import annotations

import hmac
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app import config
from app.core.email import queue_otp_email
from app.core.errors import (
    ERROR_ACCOUNT_DISABLED,
    ERROR_EMAIL_NOT_VERIFIED,
    ERROR_EMAIL_TAKEN,
    ERROR_FORBIDDEN,
    ERROR_INVALID_CREDENTIALS,
    ERROR_OTP_EXPIRED,
    ERROR_OTP_INVALID,
    ERROR_RESEND_TOO_FAST,
    ERROR_REFRESH_INVALID,
    ERROR_RESET_TOKEN_INVALID,
    ERROR_SIGN_OUT_RESTRICTED,
    ERROR_TOO_MANY_ATTEMPTS,
    ERROR_UNAUTHORIZED,
    ERROR_UNKNOWN,
    ApiError,
)
from app.core.security import (
    access_token_ttl_seconds,
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    generate_otp,
    hash_opaque_token,
    hash_password,
    hash_otp,
    verify_password,
)
from app.db.database import get_db
from app.db.models_user import Role, User, UserRole
from app.models_auth import OtpCode, PasswordResetToken, RefreshToken
from app.routes.schemas import (
    AdminUserResponse,
    AdminUserUpdateRequest,
    AuthSessionResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendOtpRequest,
    ResetPasswordRequest,
    TokenPairResponse,
    UserResponse,
    VerifyOtpRequest,
    VerifyOtpResetResult,
    VerifyOtpResult,
    VerifyOtpSessionResult,
    validate_password_policy,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Keep in sync with the RBAC seed (infrastructure/postgres/sql/03) and the
# frontend role enum (frontend_app/src/types/auth.ts).
ROLE_CUSTOMER = "customer"
ROLE_SUPER_ADMIN = "super_admin"

ROLE_TO_FRONTEND = {
    "customer": "CITIZEN",
    "science_moderator": "SCIENCE_MOD",
    "community_manager": "COMMUNITY_MGR",
    "super_admin": "SUPER_ADMIN",
}

SYSTEM_ROLES = (
    ("customer", "Customer", "Standard registered user"),
    ("science_moderator", "Science Moderator", "Review scientific content, species and observations"),
    ("community_manager", "Community Manager", "Moderate social content and manage community activities"),
    ("super_admin", "Super Admin", "Manage users, permissions and all administrative areas"),
)


# ---------- Time helpers (SQLite returns naive datetimes) ----------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _to_uuid(value: Any) -> uuid.UUID:
    """Legacy helper kept for any UUID-typed columns (id/replaced_by).
    user_id columns are VARCHAR(36) — bind them as plain strings."""
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


# ---------- Serializers ----------

def user_payload(user: User) -> UserResponse:
    """Public user fields only; never expose password_hash."""
    primary_role = user.roles[0].code if user.roles else ROLE_CUSTOMER
    return UserResponse(
        id=str(user.id),
        email=user.email,
        displayName=user.display_name,
        role=ROLE_TO_FRONTEND.get(primary_role, "CITIZEN"),
        emailVerified=user.is_verified,
    )


def admin_user_payload(user: User) -> AdminUserResponse:
    base = user_payload(user)
    return AdminUserResponse(
        **base.model_dump(),
        isActive=user.is_active,
        createdAt=user.created_at,
        updatedAt=user.updated_at,
    )


# ---------- Dependencies ----------

def ensure_default_roles(db: Session) -> None:
    """Upsert the four system roles (defensive — SQL seed 03 owns them)."""
    for code, name, description in SYSTEM_ROLES:
        role = db.scalar(select(Role).where(Role.code == code))
        if role is None:
            db.add(Role(code=code, name=name, description=description))
        else:
            role.name = name
            role.description = description
    db.flush()


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)

    if not payload or not payload.get("sub"):
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "Invalid or expired access token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = db.get(User, payload["sub"])

    if user is None or not user.is_active:
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "User not found or inactive",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not any(role.code == ROLE_SUPER_ADMIN for role in current_user.roles):
        raise ApiError(
            ERROR_FORBIDDEN,
            "Super admin permission required",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return current_user


# ---------- Domain helpers ----------

def _find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def _issue_token_pair(
    db: Session,
    user: User,
    supersede: RefreshToken | None = None,
) -> TokenPairResponse:
    """Mint an access JWT plus a rotating refresh token (stored hashed).

    When ``supersede`` is given, that token is retired in favour of the
    new one and ``replaced_by`` links them (reuse-detection signal).
    """
    raw_refresh = generate_opaque_token()
    token_id = uuid.uuid4()
    db.add(
        RefreshToken(
            id=token_id,
            user_id=str(user.id),
            token_hash=hash_opaque_token(raw_refresh),
            expires_at=_now() + timedelta(days=config.REFRESH_TOKEN_TTL_DAYS),
        )
    )
    if supersede is not None:
        supersede.revoked_at = _now()
        supersede.replaced_by = token_id
    return TokenPairResponse(
        accessToken=create_access_token(str(user.id)),
        refreshToken=raw_refresh,
        expiresIn=access_token_ttl_seconds(),
    )


def _issue_otp(
    db: Session,
    *,
    email: str,
    purpose: str,
    background_tasks: BackgroundTasks,
    display_name: str = "",
) -> None:
    """Create/replace the (email, purpose) OTP row and queue the email."""
    code = generate_otp()
    now = _now()
    record = db.get(OtpCode, {"email": email, "purpose": purpose})
    if record is None:
        record = OtpCode(email=email, purpose=purpose, code_hash="")
        db.add(record)
    record.code_hash = hash_otp(email, purpose, code)
    record.attempts = 0
    record.last_sent_at = now
    record.expires_at = now + timedelta(minutes=config.OTP_TTL_MINUTES)
    record.consumed_at = None

    queue_otp_email(
        background_tasks,
        email=email,
        code=code,
        purpose=purpose,
        display_name=display_name,
    )


def _revoke_all_refresh_tokens(db: Session, user_id) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == str(user_id), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )


# ---------- Customer authentication ----------

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    body: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    validate_password_policy(body.password)

    if _find_user_by_email(db, body.email):
        raise ApiError(
            ERROR_EMAIL_TAKEN,
            "This email is already registered.",
            status_code=status.HTTP_409_CONFLICT,
        )

    ensure_default_roles(db)
    customer_role = db.scalar(select(Role).where(Role.code == ROLE_CUSTOMER))

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        display_name=body.displayName,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=customer_role.id))

    _issue_otp(
        db,
        email=body.email,
        purpose="signup",
        background_tasks=background_tasks,
        display_name=body.displayName,
    )
    db.commit()
    db.refresh(user)

    return RegisterResponse(userId=str(user.id))


@router.post("/login", response_model=AuthSessionResponse)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db),
):
    user = _find_user_by_email(db, body.email)

    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(
            ERROR_INVALID_CREDENTIALS,
            "Email or password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_verified:
        raise ApiError(
            ERROR_EMAIL_NOT_VERIFIED,
            "Please verify your email first.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if not user.is_active:
        raise ApiError(
            ERROR_ACCOUNT_DISABLED,
            "This account is inactive.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    tokens = _issue_token_pair(db, user)
    db.commit()
    return AuthSessionResponse(user=user_payload(user), tokens=tokens)


@router.post("/verify-otp", response_model=VerifyOtpResult)
def verify_otp(
    body: VerifyOtpRequest,
    db: Session = Depends(get_db),
):
    record = db.get(OtpCode, {"email": body.email, "purpose": body.purpose})

    if record is None or record.consumed_at is not None:
        raise ApiError(ERROR_OTP_INVALID, "The code is incorrect.", 400)

    if _now() > _aware(record.expires_at):
        db.delete(record)
        db.commit()
        raise ApiError(ERROR_OTP_EXPIRED, "The code has expired.", 400)

    if record.attempts >= config.OTP_MAX_ATTEMPTS:
        db.delete(record)
        db.commit()
        raise ApiError(ERROR_TOO_MANY_ATTEMPTS, "Too many attempts.", 429)

    expected = hash_otp(body.email, body.purpose, body.otp)
    if not hmac.compare_digest(record.code_hash, expected):
        record.attempts += 1
        db.commit()
        raise ApiError(ERROR_OTP_INVALID, "The code is incorrect.", 400)

    # Code accepted — consume it.
    record.consumed_at = _now()

    user = _find_user_by_email(db, body.email)
    if user is None:
        db.commit()
        raise ApiError(ERROR_UNKNOWN, "Account not found.", 404)

    if body.purpose == "signup":
        user.is_verified = True
        tokens = _issue_token_pair(db, user)
        db.commit()
        db.refresh(user)
        return VerifyOtpSessionResult(
            session=AuthSessionResponse(user=user_payload(user), tokens=tokens)
        )

    # purpose == "reset"
    raw_token = generate_opaque_token()
    db.add(
        PasswordResetToken(
            user_id=str(user.id),
            token_hash=hash_opaque_token(raw_token),
            expires_at=_now() + timedelta(minutes=config.RESET_TOKEN_TTL_MINUTES),
        )
    )
    db.commit()
    return VerifyOtpResetResult(resetToken=raw_token)


@router.post("/resend-otp", status_code=status.HTTP_200_OK)
def resend_otp(
    body: ResendOtpRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    record = db.get(OtpCode, {"email": body.email, "purpose": body.purpose})
    if record is not None:
        sent_at = _aware(record.last_sent_at)
        if sent_at and (_now() - sent_at).total_seconds() < config.RESEND_COOLDOWN_SECONDS:
            raise ApiError(
                ERROR_RESEND_TOO_FAST,
                "Please wait before requesting another code.",
                429,
            )

    user = _find_user_by_email(db, body.email)
    if user is None:
        # Reset flow never reveals whether the email exists.
        if body.purpose == "reset":
            return None
        raise ApiError(ERROR_UNKNOWN, "Account not found.", 404)

    _issue_otp(
        db,
        email=body.email,
        purpose=body.purpose,
        background_tasks=background_tasks,
        display_name=user.display_name,
    )
    db.commit()
    return None


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    body: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = _find_user_by_email(db, body.email)
    if user is None:
        # Silent success — do not disclose whether the email is registered.
        return None

    _issue_otp(
        db,
        email=body.email,
        purpose="reset",
        background_tasks=background_tasks,
        display_name=user.display_name,
    )
    db.commit()
    return None


@router.post("/refresh", response_model=TokenPairResponse)
def refresh(
    body: RefreshRequest,
    db: Session = Depends(get_db),
):
    token_hash = hash_opaque_token(body.refreshToken)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    if record is None:
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    if record.revoked_at is not None:
        if record.replaced_by is not None:
            # Replay of a token retired by rotation → assume theft and
            # kill every active session of this user.
            _revoke_all_refresh_tokens(db, record.user_id)
            db.commit()
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    if _now() > _aware(record.expires_at):
        record.revoked_at = _now()
        db.commit()
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    user = db.get(User, str(record.user_id))
    if user is None or not user.is_active:
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    # Rotation: retire the presented token and mint a new pair.
    tokens = _issue_token_pair(db, user, supersede=record)
    db.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    body: LogoutRequest,
    db: Session = Depends(get_db),
):
    token_hash = hash_opaque_token(body.refreshToken)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    # Business rule (web only): on the web build, a freshly registered
    # account cannot sign out until it is AUTH_SIGNOUT_COOLDOWN_DAYS old
    # (default 7). This guards against cookie/token churn from throwaway
    # accounts. Mobile (or a missing platform) is never restricted.
    # 0 disables the rule entirely.
    is_web = (body.platform or "").lower() == "web"
    if is_web and record is not None and config.AUTH_SIGNOUT_COOLDOWN_DAYS > 0:
        owner = db.get(User, str(record.user_id))
        if owner is not None:
            created = _aware(owner.created_at)
            min_age = timedelta(days=config.AUTH_SIGNOUT_COOLDOWN_DAYS)
            if (_now() - created) < min_age:
                raise ApiError(
                    ERROR_SIGN_OUT_RESTRICTED,
                    "Sign-out is not allowed until "
                    f"{config.AUTH_SIGNOUT_COOLDOWN_DAYS} days after "
                    "account creation.",
                    status.HTTP_403_FORBIDDEN,
                )

    if record is not None and record.revoked_at is None:
        record.revoked_at = _now()
        db.commit()
    # Idempotent: an unknown/expired token still answers 200.
    return None


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    validate_password_policy(body.newPassword)

    token_hash = hash_opaque_token(body.resetToken)
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )

    if (
        record is None
        or record.used_at is not None
        or _now() > _aware(record.expires_at)
    ):
        raise ApiError(
            ERROR_RESET_TOKEN_INVALID,
            "This reset session has expired. Please start again.",
            400,
        )

    user = db.get(User, str(record.user_id))
    if user is None:
        raise ApiError(ERROR_RESET_TOKEN_INVALID, "Reset session expired.", 400)

    user.password_hash = hash_password(body.newPassword)
    record.used_at = _now()
    # A password change ends every existing session.
    _revoke_all_refresh_tokens(db, user.id)
    db.commit()
    return None


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return user_payload(current_user)


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only change their own profile fields.
    if body.displayName is not None:
        current_user.display_name = body.displayName
    if body.avatarUrl is not None:
        current_user.avatar_url = body.avatarUrl

    db.commit()
    db.refresh(current_user)
    return user_payload(current_user)


# ---------- Admin: customer management ----------

@admin_router.get("", response_model=dict)
def list_users(
    q: str | None = None,
    active: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(User).order_by(User.created_at.desc())

    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                User.email.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )

    if active is not None:
        stmt = stmt.where(User.is_active == active)

    users = db.scalars(stmt.offset(offset).limit(limit)).unique().all()

    return {
        "items": [admin_user_payload(user).model_dump() for user in users],
        "offset": offset,
        "limit": limit,
    }


@admin_router.get("/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    return admin_user_payload(user)


@admin_router.patch("/{user_id}", response_model=AdminUserResponse)
def admin_update_user(
    user_id: str,
    body: AdminUserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    data = body.model_dump(exclude_unset=True)

    if user.id == admin.id and data.get("isActive") is False:
        raise ApiError(
            ERROR_UNKNOWN,
            "Admin cannot deactivate their own account",
            400,
        )

    if body.displayName is not None:
        user.display_name = body.displayName
    if body.avatarUrl is not None:
        user.avatar_url = body.avatarUrl
    if body.isActive is not None:
        user.is_active = body.isActive
    if body.isVerified is not None:
        user.is_verified = body.isVerified

    db.commit()
    db.refresh(user)
    return admin_user_payload(user)


@admin_router.post("/{user_id}/deactivate", status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    if user.id == admin.id:
        raise ApiError(
            ERROR_UNKNOWN,
            "Admin cannot deactivate their own account",
            400,
        )

    user.is_active = False
    _revoke_all_refresh_tokens(db, user.id)
    db.commit()
    return {"message": "User deactivated", "userId": str(user.id)}


@admin_router.post("/{user_id}/activate", status_code=status.HTTP_200_OK)
def activate_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    user.is_active = True
    db.commit()
    return {"message": "User activated", "userId": str(user.id)}


# ---------- Initial admin setup ----------

def bootstrap_admin(db: Session) -> None:
    """Create the first super admin if credentials are configured."""
    email = config.BOOTSTRAP_ADMIN_EMAIL
    password = config.BOOTSTRAP_ADMIN_PASSWORD

    if not email or not password:
        return

    existing = _find_user_by_email(db, email)
    if existing is not None:
        return

    ensure_default_roles(db)
    admin_role = db.scalar(select(Role).where(Role.code == ROLE_SUPER_ADMIN))

    admin_user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=config.BOOTSTRAP_ADMIN_NAME,
        is_active=True,
        is_verified=True,
    )
    db.add(admin_user)
    db.flush()
    db.add(UserRole(user_id=admin_user.id, role_id=admin_role.id))
    db.commit()
