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
import json
import mimetypes
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import delete, func, or_, select, text, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, EmailStr, Field, field_validator

from app import config
from app.core.email_sender import queue_otp_email
from app.core.errors import (
    ERROR_FORBIDDEN,
    ERROR_ACCOUNT_DISABLED,
    ERROR_EMAIL_NOT_VERIFIED,
    ERROR_EMAIL_TAKEN,
    ERROR_INVALID_CREDENTIALS,
    ERROR_OTP_EXPIRED,
    ERROR_OTP_INVALID,
    ERROR_RESEND_TOO_FAST,
    ERROR_REFRESH_INVALID,
    ERROR_RESET_TOKEN_INVALID,
    ERROR_SIGN_OUT_RESTRICTED,
    ERROR_TOO_MANY_ATTEMPTS,
    ERROR_UNKNOWN,
    ApiError,
)
from app.core.jwt_handler import (
    ROLE_SUPER_ADMIN,
    access_token_ttl_seconds,
    create_access_token,
    get_current_user,
    require_admin,
)
from app.core.otp_generation import generate_otp, hash_otp
from app.core.security import (
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.db.database import get_db
from app.db.models_user import Role, User, UserRole
from app.models_auth import (
    AccountDeletionToken,
    AdminAuditLog,
    OAuthAccount,
    OtpCode,
    PasswordResetToken,
    RefreshToken,
)
from app.routes.schemas import (
    AdminLoginRequest,
    AdminUserResponse,
    AdminUserUpdateRequest,
    AuthSessionResponse,
    DeleteAccountRequest,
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
    VerifyOtpDeleteResult,
    VerifyOtpResetResult,
    VerifyOtpResult,
    VerifyOtpSessionResult,
    validate_password_policy,
    normalize_admin_username,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])
system_admin_router = APIRouter(prefix="/admin", tags=["Admin - System"])

# Keep in sync with the RBAC seed (infrastructure/postgres/sql/03) and the
# frontend role enum (frontend_app/src/types/auth.ts).
ROLE_CUSTOMER = "customer"
AVATAR_DIR = Path(__file__).resolve().parents[2] / "uploads" / "avatars"
MAX_AVATAR_BYTES = 15 * 1024 * 1024
AVATAR_TYPES = {
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/jpg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/webp": (".webp", lambda data: data.startswith(b"RIFF") and data[8:12] == b"WEBP"),
}


def require_permissions(*permission_codes: str):
    def dependency(
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if any(role.code == ROLE_SUPER_ADMIN for role in user.roles):
            return user
        # Unit tests use a schema-less SQLite DB and have no permission tables.
        # Production always resolves the fine-grained grants in PostgreSQL.
        if db.get_bind().dialect.name != "postgresql":
            raise ApiError(ERROR_FORBIDDEN, "Insufficient permission.", 403)
        rows = db.execute(
            text(
                """SELECT DISTINCT p.code
                   FROM auth.permissions p
                   JOIN auth.role_permissions rp ON rp.permission_id = p.id
                   JOIN auth.user_roles ur ON ur.role_id = rp.role_id
                   WHERE ur.user_id = :user_id"""
            ),
            {"user_id": str(user.id)},
        ).scalars().all()
        if set(rows).intersection(permission_codes):
            return user
        raise ApiError(ERROR_FORBIDDEN, "Insufficient permission.", 403)

    return dependency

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
    """Public user fields only; prefer a privileged role when one is assigned."""
    role_priority = ("super_admin", "science_moderator", "community_manager", ROLE_CUSTOMER)
    assigned = {role.code for role in user.roles}
    primary_role = next((code for code in role_priority if code in assigned), ROLE_CUSTOMER)
    return UserResponse(
        id=str(user.id),
        email=user.email,
        displayName=user.display_name,
        role=ROLE_TO_FRONTEND.get(primary_role, "CITIZEN"),
        emailVerified=user.is_verified,
        avatarUrl=user.avatar_url,
        phone=user.phone,
        location=user.location,
    )


def admin_user_payload(user: User) -> AdminUserResponse:
    base = user_payload(user)
    return AdminUserResponse(
        **base.model_dump(),
        username=user.username,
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
    db.flush()
    if supersede is not None:
        supersede.revoked_at = _now()
        supersede.replaced_by = token_id
    return TokenPairResponse(
        accessToken=create_access_token(str(user.id), user.session_version),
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


def _invalidate_all_sessions(db: Session, user: User) -> None:
    """Immediately invalidate access JWTs and revoke every refresh token."""
    user.session_version += 1
    _revoke_all_refresh_tokens(db, user.id)


class CreateAdminUserRequest(BaseModel):
    username: str
    email: EmailStr
    displayName: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    roleCode: Literal["science_moderator", "community_manager"]

    _normalize_username = field_validator("username")(normalize_admin_username)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("displayName")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Display name must not be blank")
        return value

class RoleAssignmentRequest(BaseModel):
    roleCode: Literal["customer", "science_moderator", "community_manager"]

class RolePermissionsRequest(BaseModel):
    permissionCodes: list[str]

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


def _login_session(
    body: LoginRequest,
    db: Session,
):
    login_email = body.email.strip().lower()
    if login_email == "the_admin":
        login_email = "the_admin@wildnote.local"
    elif login_email == config.BOOTSTRAP_ADMIN_USERNAME and config.BOOTSTRAP_ADMIN_EMAIL:
        login_email = config.BOOTSTRAP_ADMIN_EMAIL
    user = _find_user_by_email(db, login_email)

    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(
            ERROR_INVALID_CREDENTIALS,
            "Email or password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    role_codes = {role.code for role in user.roles}
    if ROLE_CUSTOMER not in role_codes:
        # Each web app has its own entry point and receives only its audience's sessions.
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


@router.post("/login", response_model=AuthSessionResponse)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db),
):
    return _login_session(body, db)


@system_admin_router.post("/auth/login", response_model=AuthSessionResponse)
def admin_login(
    body: AdminLoginRequest,
    db: Session = Depends(get_db),
):
    """Provisioned admins use username/password; email is only for recovery."""
    user = db.scalar(select(User).where(User.username == body.username))
    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(ERROR_INVALID_CREDENTIALS, "Username or password is incorrect.", 401)
    if not {r.code for r in user.roles}.intersection({ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}):
        raise ApiError(ERROR_INVALID_CREDENTIALS, "Username or password is incorrect.", 401)
    if not user.is_active:
        raise ApiError(ERROR_ACCOUNT_DISABLED, "This account is inactive.", 403)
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

    if body.purpose == "delete":
        raw_token = generate_opaque_token()
        db.add(
            AccountDeletionToken(
                user_id=str(user.id),
                token_hash=hash_opaque_token(raw_token),
                expires_at=_now() + timedelta(minutes=config.RESET_TOKEN_TTL_MINUTES),
            )
        )
        db.commit()
        return VerifyOtpDeleteResult(deletionToken=raw_token)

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
    if body.purpose == "delete":
        # Deletion codes may only be requested by the authenticated owner.
        raise ApiError(ERROR_FORBIDDEN, "Use the account deletion confirmation flow.", 403)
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
        if body.purpose in ("reset", "delete"):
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


@router.post("/me/delete-code", status_code=status.HTTP_200_OK)
def request_account_deletion_code(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Email a fresh confirmation code to the signed-in account owner."""
    if {role.code for role in current_user.roles}.intersection(
        {ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}
    ):
        raise ApiError(ERROR_FORBIDDEN, "Admin accounts cannot self-delete here.", 403)
    record = db.get(
        OtpCode,
        {"email": current_user.email, "purpose": "delete"},
    )
    if record is not None:
        sent_at = _aware(record.last_sent_at)
        if sent_at and (_now() - sent_at).total_seconds() < config.RESEND_COOLDOWN_SECONDS:
            raise ApiError(
                ERROR_RESEND_TOO_FAST,
                "Please wait before requesting another code.",
                429,
            )
    _issue_otp(
        db,
        email=current_user.email,
        purpose="delete",
        background_tasks=background_tasks,
        display_name=current_user.display_name,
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
    _invalidate_all_sessions(db, user)
    db.commit()
    return None


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return user_payload(current_user)


class AvatarBase64Request(BaseModel):
    dataUrl: str = Field(..., min_length=16, max_length=22_000_000)


def _detect_and_save_avatar(contents: bytes, current_user: User, db: Session) -> dict[str, str]:
    if not contents:
        raise HTTPException(status_code=415, detail="Uploaded file is empty")
    if len(contents) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="Profile photo must be 15 MB or smaller")

    import base64
    import io
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        raw_img = Image.open(io.BytesIO(contents))
        if raw_img.format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError("Unsupported image format")
        img = ImageOps.exif_transpose(raw_img).convert("RGB")
        # Resize avatar chuẩn 256x256 tối ưu dung lượng lưu trữ trực tiếp trong PostgreSQL DB
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        compressed_bytes = buf.getvalue()
        b64_str = base64.b64encode(compressed_bytes).decode("ascii")
        avatar_data_url = f"data:image/jpeg;base64,{b64_str}"
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=415,
            detail="The uploaded file is not a valid JPEG, PNG, or WebP image",
        ) from None

    previous_url = current_user.avatar_url
    current_user.avatar_url = avatar_data_url
    db.commit()
    db.refresh(current_user)

    # Dọn dẹp file avatar cũ trên ổ cứng (nếu trước đây từng lưu ra disk)
    if previous_url and re.fullmatch(r"/auth/avatars/[a-f0-9]{32}\.(?:jpg|png|webp)", previous_url):
        previous_file = AVATAR_DIR / previous_url.rsplit("/", 1)[1]
        if previous_file.is_file():
            try:
                previous_file.unlink()
            except Exception:
                pass

    return {"avatarUrl": avatar_data_url}


@router.post("/me/avatar")
async def upload_my_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contents = await file.read(MAX_AVATAR_BYTES + 1)
    return _detect_and_save_avatar(contents, current_user, db)


@router.post("/me/avatar/base64")
def upload_my_avatar_base64(
    body: AvatarBase64Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import base64

    raw = body.dataUrl.strip()
    if raw.lower().startswith("data:") and "," in raw:
        raw = raw.split(",", 1)[1]
    raw = "".join(raw.split())
    try:
        contents = base64.b64decode(raw, validate=True)
    except Exception:
        raise HTTPException(status_code=415, detail="Invalid base64 image data")
    return _detect_and_save_avatar(contents, current_user, db)


@router.get("/avatars/{filename}")
def get_avatar(filename: str):
    if not re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp)", filename):
        raise HTTPException(status_code=404, detail="Profile photo not found")
    path = AVATAR_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Profile photo not found")
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "public, max-age=300"})


@router.get("/me/permissions")
def get_my_permissions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        text(
            """SELECT DISTINCT p.code
               FROM auth.permissions p
               JOIN auth.role_permissions rp ON rp.permission_id = p.id
               JOIN auth.user_roles ur ON ur.role_id = rp.role_id
               WHERE ur.user_id = :user_id
               ORDER BY p.code"""
        ),
        {"user_id": str(current_user.id)},
    ).all()
    return {"permissionCodes": [row.code for row in rows]}


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only change their own profile fields.
    data = body.model_dump(exclude_unset=True)
    if "displayName" in data and data["displayName"] is not None:
        current_user.display_name = data["displayName"]
    if "avatarUrl" in data:
        current_user.avatar_url = data["avatarUrl"]
    if "phone" in data:
        current_user.phone = data["phone"]
    if "location" in data:
        current_user.location = data["location"]

    db.commit()
    db.refresh(current_user)
    return user_payload(current_user)


# ---------- Admin: customer management ----------


@admin_router.post("", status_code=status.HTTP_201_CREATED)
def create_admin_user(
    body: CreateAdminUserRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create an admin username and password, with an email for OTP recovery."""
    validate_password_policy(body.password)
    if db.scalar(select(User.id).where(func.lower(User.email) == body.email)):
        raise ApiError(ERROR_EMAIL_TAKEN, "This email is already registered.", status_code=409)
    if db.scalar(select(User.id).where(func.lower(User.username) == body.username)):
        raise ApiError("USERNAME_TAKEN", "This username is already in use.", 409)
    role = db.scalar(select(Role).where(Role.code == body.roleCode))
    if role is None:
        ensure_default_roles(db)
        role = db.scalar(select(Role).where(Role.code == body.roleCode))
    user = User(
        username=body.username,
        email=body.email,
        password_hash=hash_password(body.password),
        display_name=body.displayName,
        is_active=True,
        is_verified=False,
    )
    try:
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=admin.id))
        db.add(AdminAuditLog(actor_user_id=admin.id, target_user_id=user.id,
                            action_code="admin.account.created",
                            payload={"roleCode": body.roleCode, "username": body.username}))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError("ACCOUNT_CONFLICT", "Username or recovery email is already in use.", 409) from None
    return {
        "userId": str(user.id),
        "username": user.username,
        "email": user.email,
        "role": body.roleCode,
        "verificationEmailQueued": False,
        "note": "Sign in with the assigned username and password. Email is used for password recovery.",
    }
@admin_router.get("", response_model=dict)
def list_users(
    q: str | None = None,
    active: bool | None = None,
    roleCode: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_permissions("auth.users.view")),
    db: Session = Depends(get_db),
):
    stmt = select(User).order_by(User.created_at.desc())
    count_stmt = select(func.count(User.id))

    if q:
        pattern = f"%{q.strip()}%"
        condition = (
            or_(
                User.email.ilike(pattern),
                User.username.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    if active is not None:
        stmt = stmt.where(User.is_active == active)
        count_stmt = count_stmt.where(User.is_active == active)

    if roleCode:
        stmt = stmt.where(User.roles.any(Role.code == roleCode))
        count_stmt = count_stmt.where(User.roles.any(Role.code == roleCode))

    users = db.scalars(stmt.offset(offset).limit(limit)).unique().all()
    total = db.scalar(count_stmt) or 0

    return {
        "items": [admin_user_payload(user).model_dump() for user in users],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@admin_router.get("/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: str,
    _: User = Depends(require_permissions("auth.users.view")),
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
    admin: User = Depends(require_permissions("auth.users.manage")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    if body.displayName is not None:
        user.display_name = body.displayName
    if "avatarUrl" in body.model_fields_set:
        user.avatar_url = body.avatarUrl

    db.commit()
    db.refresh(user)
    return admin_user_payload(user)


@admin_router.post("/{user_id}/deactivate", status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_permissions("auth.users.manage")),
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
    _invalidate_all_sessions(db, user)
    db.commit()
    return {"message": "User deactivated", "userId": str(user.id)}


@admin_router.post("/{user_id}/activate", status_code=status.HTTP_200_OK)
def activate_user(
    user_id: str,
    _: User = Depends(require_permissions("auth.users.manage")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    user.is_active = True
    db.commit()
    return {"message": "User activated", "userId": str(user.id)}


def _permanently_delete_user(
    db: Session,
    user: User,
    *,
    actor_user_id: str | None,
) -> dict[str, Any]:
    """Delete an account and its owned records in one transaction."""
    uid = str(user.id)
    email = user.email
    role_codes = sorted(role.code for role in user.roles)

    db.execute(delete(RefreshToken).where(RefreshToken.user_id == uid))
    db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == uid))
    db.execute(delete(AccountDeletionToken).where(AccountDeletionToken.user_id == uid))
    db.execute(delete(OAuthAccount).where(OAuthAccount.user_id == uid))
    db.execute(delete(OtpCode).where(OtpCode.email == email))

    if db.get_bind().dialect.name == "postgresql":
        # User-owned data spans multiple service schemas in the shared DB.
        for stmt in (
            "DELETE FROM community.post_reactions WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.comments WHERE author_user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.posts WHERE author_user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.field_journals WHERE owner_user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.event_participants WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.challenge_participants WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.user_badges WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.xp_transactions WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.user_xp WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.support_tickets WHERE user_id = :uid",
            "DELETE FROM community.content_reports WHERE reporter_user_id = :uid",
            "DELETE FROM biodiversity.observations WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM biodiversity.species_proposals WHERE proposed_by = :uid",
            "DELETE FROM ai_vision.scan_feedback WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM ai_vision.scans WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM chatbot.message_feedback WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM chatbot.conversations WHERE user_id = CAST(:uid AS uuid)",
        ):
            db.execute(text(stmt), {"uid": uid})

        db.execute(
            text("UPDATE auth.admin_audit_log SET actor_user_id = NULL WHERE actor_user_id = :uid"),
            {"uid": uid},
        )
        db.execute(text("DELETE FROM auth.users WHERE id = :uid"), {"uid": uid})
        db.execute(
            text(
                "INSERT INTO auth.admin_audit_log "
                "(actor_user_id, action_code, payload) "
                "VALUES (:actor, 'user.deleted', CAST(:payload AS jsonb))"
            ),
            {
                "actor": actor_user_id,
                "payload": json.dumps(
                    {"userId": uid, "email": email, "roleCodes": role_codes}
                ),
            },
        )
    else:
        # SQLite test databases contain auth tables only.
        db.execute(
            update(UserRole).where(UserRole.assigned_by == uid).values(assigned_by=None)
        )
        db.execute(delete(UserRole).where(UserRole.user_id == uid))
        db.execute(
            update(AdminAuditLog)
            .where(AdminAuditLog.actor_user_id == uid)
            .values(actor_user_id=None)
        )
        db.execute(
            update(AdminAuditLog)
            .where(AdminAuditLog.target_user_id == uid)
            .values(target_user_id=None)
        )
        db.execute(delete(User).where(User.id == uid))
        db.add(
            AdminAuditLog(
                actor_user_id=actor_user_id,
                action_code="user.deleted",
                payload={"userId": uid, "email": email, "roleCodes": role_codes},
            )
        )

    db.commit()
    return {"deleted": True, "userId": uid, "email": email, "roleCodes": role_codes}


@admin_router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Permanently remove an account (super admin only)."""
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    if str(user.id) == str(admin.id):
        raise ApiError(ERROR_UNKNOWN, "You cannot delete your own account.", 400)

    return _permanently_delete_user(db, user, actor_user_id=str(admin.id))


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    body: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete the signed-in customer after email OTP confirmation."""
    role_codes = {role.code for role in current_user.roles}
    if ROLE_CUSTOMER not in role_codes or role_codes.intersection(
        {ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}
    ):
        raise ApiError(ERROR_FORBIDDEN, "Admin accounts cannot self-delete here.", 403)

    record = db.scalar(
        select(AccountDeletionToken).where(
            AccountDeletionToken.token_hash == hash_opaque_token(body.deletionToken)
        )
    )
    if (
        record is None
        or record.user_id != str(current_user.id)
        or record.used_at is not None
        or _now() > _aware(record.expires_at)
    ):
        raise ApiError("DELETE_TOKEN_INVALID", "Deletion confirmation has expired.", 400)

    record.used_at = _now()
    return _permanently_delete_user(db, current_user, actor_user_id=None)



@system_admin_router.get("/dashboard")
def admin_dashboard(
    _: User = Depends(require_permissions(
        "auth.users.view",
        "auth.users.manage",
        "auth.roles.assign",
        "biodiversity.observations.review",
        "biodiversity.species.create",
        "biodiversity.species.update",
        "biodiversity.species.approve",
        "biodiversity.media.manage",
        "community.posts.moderate",
        "community.comments.moderate",
        "community.challenges.manage",
        "community.events.manage",
        "ai.feedback.review",
        "ai.quota.view",
    )),
    db: Session = Depends(get_db),
):
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    species_count = db.execute(text("SELECT count(*) FROM biodiversity.species")).scalar_one()
    observation_count = db.execute(text("SELECT count(*) FROM biodiversity.observations")).scalar_one()
    pending_observations = db.execute(
        text("SELECT count(*) FROM biodiversity.observations WHERE status = 'pending'")
    ).scalar_one()
    pending_proposals = db.execute(
        text("SELECT count(*) FROM biodiversity.species_proposals WHERE status = 'pending'")
    ).scalar_one()
    active_posts = db.execute(
        text("SELECT count(*) FROM community.posts WHERE status = 'active'")
    ).scalar_one()
    scan_count = db.execute(text("SELECT count(*) FROM ai_vision.scans")).scalar_one()

    monthly_rows = db.execute(
        text(
            """SELECT date_trunc('month', created_at)::date AS month, count(*) AS users
               FROM auth.users
               WHERE created_at >= date_trunc('month', now()) - interval '5 months'
               GROUP BY 1 ORDER BY 1"""
        )
    ).all()
    monthly_counts = {row.month: row.users for row in monthly_rows}
    current_month = datetime.now(timezone.utc).date().replace(day=1)
    new_users = []
    for months_ago in range(5, -1, -1):
        month_index = current_month.month - 1 - months_ago
        year = current_month.year + month_index // 12
        month = month_index % 12 + 1
        month_start = current_month.replace(year=year, month=month)
        new_users.append(
            {
                "month": month_start.strftime("%b"),
                "users": monthly_counts.get(month_start, 0),
            }
        )

    species_rows = db.execute(
        text(
            """SELECT COALESCE(NULLIF(conservation_status, ''), 'Unclassified') AS name,
                      count(*) AS value
               FROM biodiversity.species
               GROUP BY 1 ORDER BY value DESC, name"""
        )
    ).all()
    species_colors = ("#97bf04", "#4b8f5a", "#d99b24", "#cf5a4a", "#6e8aa6", "#9d81b5")
    species = [
        {"name": row.name, "value": row.value, "color": species_colors[index % len(species_colors)]}
        for index, row in enumerate(species_rows)
    ]

    activity_rows = db.execute(
        text(
            """SELECT a.id, actor.display_name AS actor_name, actor.email AS actor_email,
                      a.action_code, COALESCE(target.display_name, a.target_user_id, '') AS target,
                      a.created_at
               FROM auth.admin_audit_log a
               JOIN auth.users actor ON actor.id = a.actor_user_id
               LEFT JOIN auth.users target ON target.id = a.target_user_id
               ORDER BY a.created_at DESC LIMIT 10"""
        )
    ).all()
    activity = [
        {
            "id": str(row.id),
            "user": row.actor_name,
            "email": row.actor_email,
            "action": row.action_code,
            "target": row.target,
            "time": row.created_at.isoformat(),
            "status": "neutral",
            "statusLabel": "Recorded",
        }
        for row in activity_rows
    ]

    return {
        "stats": [
            {"key": "users", "label": "Registered users", "value": str(total_users), "delta": f"{active_users} active accounts"},
            {"key": "species", "label": "Species catalogue", "value": str(species_count), "delta": "Catalogue records"},
            {"key": "observations", "label": "Observations", "value": str(observation_count), "delta": f"{pending_observations} pending review"},
            {"key": "scans", "label": "AI scans", "value": str(scan_count), "delta": "Persisted scan records"},
        ],
        "newUsers": new_users,
        "species": species,
        "activity": activity,
        "pendingSpeciesProposals": pending_proposals,
        "activePosts": active_posts,
    }


@system_admin_router.get("/roles")
def list_system_roles(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Role, func.count(UserRole.user_id))
        .outerjoin(UserRole, UserRole.role_id == Role.id)
        .group_by(Role.id)
        .order_by(Role.code)
    ).all()
    return {
        "items": [
            {
                "code": role.code,
                "name": role.name,
                "description": role.description,
                "users": user_count,
            }
            for role, user_count in rows
        ]
    }


@system_admin_router.get("/permissions")
def list_system_permissions(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Permission catalogue plus which roles hold each permission (RBAC matrix)."""
    rows = db.execute(
        text(
            """SELECT p.code, p.service_name, p.description, r.code AS role_code
               FROM auth.permissions p
               LEFT JOIN auth.role_permissions rp ON rp.permission_id = p.id
               LEFT JOIN auth.roles r ON r.id = rp.role_id
               ORDER BY p.service_name, p.code"""
        )
    ).all()
    permissions: dict[str, dict[str, Any]] = {}
    for code, service_name, description, role_code in rows:
        entry = permissions.setdefault(
            code,
            {"code": code, "serviceName": service_name, "description": description, "roles": []},
        )
        if role_code and role_code not in entry["roles"]:
            entry["roles"].append(role_code)
    return {"items": list(permissions.values())}


@system_admin_router.put("/roles/{role_code}/permissions")
def update_role_permissions(
    role_code: str,
    body: RolePermissionsRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    role = db.scalar(select(Role).where(Role.code == role_code))
    if role is None:
        raise ApiError(ERROR_UNKNOWN, "Role not found.", 404)

    permission_codes = sorted(set(body.permissionCodes))
    rows = db.execute(
        text("SELECT id, code FROM auth.permissions WHERE code = ANY(:codes)"),
        {"codes": permission_codes},
    ).all()
    found_codes = {row.code for row in rows}
    missing_codes = sorted(set(permission_codes) - found_codes)
    if missing_codes:
        raise ApiError(
            ERROR_UNKNOWN,
            f"Unknown permission code(s): {', '.join(missing_codes)}",
            422,
        )

    db.execute(text("DELETE FROM auth.role_permissions WHERE role_id = :role_id"), {"role_id": role.id})
    for row in rows:
        db.execute(
            text(
                """INSERT INTO auth.role_permissions (role_id, permission_id)
                   VALUES (:role_id, :permission_id)"""
            ),
            {"role_id": role.id, "permission_id": row.id},
        )
    db.execute(
        text(
            """INSERT INTO auth.admin_audit_log
                   (actor_user_id, action_code, payload)
               VALUES (:actor, 'role.permissions.updated', CAST(:payload AS jsonb))"""
        ),
        {
            "actor": str(admin.id),
            "payload": json.dumps({"roleCode": role_code, "permissionCodes": permission_codes}),
        },
    )
    db.commit()
    return {"roleCode": role_code, "permissionCodes": permission_codes}


@system_admin_router.get("/audit")
def list_admin_audit(
    limit: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text(
            """SELECT a.id, a.action_code, a.payload, a.created_at,
                      actor.display_name AS actor_name
               FROM auth.admin_audit_log a
               JOIN auth.users actor ON actor.id = a.actor_user_id
               ORDER BY a.created_at DESC LIMIT :limit"""
        ),
        {"limit": limit},
    ).all()
    return {
        "items": [
            {
                "id": str(row.id),
                "action": row.action_code,
                "details": row.payload,
                "createdAt": row.created_at.isoformat(),
                "actor": row.actor_name,
            }
            for row in rows
        ]
    }


@admin_router.put("/{user_id}/role")
def assign_user_role(
    user_id: str,
    body: RoleAssignmentRequest,
    admin: User = Depends(require_permissions("auth.roles.assign")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    if user.id == admin.id and any(r.code == ROLE_SUPER_ADMIN for r in user.roles):
        raise ApiError(ERROR_FORBIDDEN, "You cannot remove your own Super Admin role.", 403)
    if body.roleCode != ROLE_CUSTOMER and not user.is_verified and not user.username:
        raise ApiError(ERROR_UNKNOWN, "Verify this user's email before granting an admin role.", 409)
    role = db.scalar(select(Role).where(Role.code == body.roleCode))
    if role is None:
        raise ApiError(ERROR_UNKNOWN, "Role not found.", 404)
    db.execute(delete(UserRole).where(UserRole.user_id == user.id))
    db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=admin.id))
    db.execute(
        text("INSERT INTO auth.admin_audit_log (actor_user_id, target_user_id, action_code, payload) VALUES (:actor, :target, 'user.role.assigned', CAST(:payload AS jsonb))"),
        {"actor": str(admin.id), "target": str(user.id), "payload": '{"roleCode":"' + body.roleCode + '"}'},
    )
    db.commit()
    db.expire(user, ["roles"])
    db.refresh(user)
    return admin_user_payload(user)
# ---------- Initial admin setup ----------

def bootstrap_admin(db: Session) -> None:
    """Create the first super admin if credentials are configured.

    Idempotent on BOTH email and username: a pre-existing account that
    owns the bootstrap username (but a different email) must be left
    alone instead of triggering a unique-constraint crash at startup.
    """
    email = config.BOOTSTRAP_ADMIN_EMAIL
    password = config.BOOTSTRAP_ADMIN_PASSWORD

    if not email or not password:
        return

    existing = _find_user_by_email(db, email)
    if existing is not None:
        return

    username = normalize_admin_username(config.BOOTSTRAP_ADMIN_USERNAME)
    if db.scalar(select(User).where(User.username == username)) is not None:
        return

    ensure_default_roles(db)
    admin_role = db.scalar(select(Role).where(Role.code == ROLE_SUPER_ADMIN))

    admin_user = User(
        username=normalize_admin_username(config.BOOTSTRAP_ADMIN_USERNAME),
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
