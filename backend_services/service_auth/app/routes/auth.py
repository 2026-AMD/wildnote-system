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
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: hashlib.
import hashlib
# Nạp thành phần cần dùng: hmac.
import hmac
# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: mimetypes.
import mimetypes
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal
# Nạp thành phần cần dùng: urlsplit.
from urllib.parse import urlsplit
# Nạp thành phần cần dùng: APIRouter, BackgroundTasks, Depends.
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Response, UploadFile, status
# Nạp thành phần cần dùng: FileResponse.
from fastapi.responses import FileResponse
# Nạp thành phần cần dùng: delete, func, or_.
from sqlalchemy import delete, func, or_, select, text, update
# Nạp thành phần cần dùng: Session.
from sqlalchemy.orm import Session
# Nạp thành phần cần dùng: IntegrityError.
from sqlalchemy.exc import IntegrityError
# Nạp thành phần cần dùng: BaseModel, EmailStr, Field.
from pydantic import BaseModel, EmailStr, Field, field_validator

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: queue_otp_email.
from app.core.email_sender import queue_otp_email
# Nạp thành phần cần dùng: ERROR_FORBIDDEN, ERROR_ACCOUNT_DISABLED, ERROR_EMAIL_NOT_VERIFIED.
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
# Nạp thành phần cần dùng: ROLE_SUPER_ADMIN, access_token_ttl_seconds, create_access_token.
from app.core.jwt_handler import (
    ROLE_SUPER_ADMIN,
    access_token_ttl_seconds,
    create_access_token,
    get_current_user,
    require_admin,
)
# Nạp thành phần cần dùng: generate_otp, hash_otp.
from app.core.otp_generation import generate_otp, hash_otp
# Nạp thành phần cần dùng: generate_opaque_token, hash_opaque_token, hash_password.
from app.core.security import (
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
# Nạp thành phần cần dùng: get_db.
from app.db.database import get_db
# Nạp thành phần cần dùng: Role, User, UserRole.
from app.db.models_user import Role, User, UserRole
# Nạp thành phần cần dùng: AccountDeletionToken, AdminAuditLog, OAuthAccount.
from app.models_auth import (
    AccountDeletionToken,
    AdminAuditLog,
    OAuthAccount,
    OtpCode,
    PasswordResetToken,
    RefreshToken,
)
# Nạp thành phần cần dùng: AdminLoginRequest, AdminUserResponse, AdminUserUpdateRequest.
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

# Gán giá trị cho router.
router = APIRouter(prefix="/auth", tags=["Authentication"])
# Gán giá trị cho admin_router.
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])
# Gán giá trị cho system_admin_router.
system_admin_router = APIRouter(prefix="/admin", tags=["Admin - System"])

# Keep in sync with the RBAC seed (infrastructure/postgres/sql/03) and the
# frontend role enum (frontend_app/src/types/auth.ts).
ROLE_CUSTOMER = "customer"
# Gán giá trị cho AVATAR_DIR.
AVATAR_DIR = Path(__file__).resolve().parents[2] / "uploads" / "avatars"
# Gán giá trị cho MAX_AVATAR_BYTES.
MAX_AVATAR_BYTES = 15 * 1024 * 1024
# Gán giá trị cho AVATAR_TYPES.
AVATAR_TYPES = {
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/jpg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/webp": (".webp", lambda data: data.startswith(b"RIFF") and data[8:12] == b"WEBP"),
}


# Định nghĩa hàm require_permissions và các bước xử lý của hàm.
def require_permissions(*permission_codes: str):
    # Định nghĩa hàm dependency và các bước xử lý của hàm.
    def dependency(
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if any(role.code == ROLE_SUPER_ADMIN for role in user.roles):
            # Trả kết quả cho nơi gọi hàm.
            return user
        # Unit tests use a schema-less SQLite DB and have no permission tables.
        # Production always resolves the fine-grained grants in PostgreSQL.
        if db.get_bind().dialect.name != "postgresql":
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError(ERROR_FORBIDDEN, "Insufficient permission.", 403)
        # Gán giá trị cho rows.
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
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if set(rows).intersection(permission_codes):
            # Trả kết quả cho nơi gọi hàm.
            return user
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_FORBIDDEN, "Insufficient permission.", 403)

    # Trả kết quả cho nơi gọi hàm.
    return dependency

# Gán giá trị cho ROLE_TO_FRONTEND.
ROLE_TO_FRONTEND = {
    "customer": "CITIZEN",
    "science_moderator": "SCIENCE_MOD",
    "community_manager": "COMMUNITY_MGR",
    "super_admin": "SUPER_ADMIN",
}

# Gán giá trị cho SYSTEM_ROLES.
SYSTEM_ROLES = (
    ("customer", "Customer", "Standard registered user"),
    ("science_moderator", "Science Moderator", "Review scientific content, species and observations"),
    ("community_manager", "Community Manager", "Moderate social content and manage community activities"),
    ("super_admin", "Super Admin", "Manage users, permissions and all administrative areas"),
)


# ---------- Time helpers (SQLite returns naive datetimes) ----------

# Định nghĩa hàm _now và các bước xử lý của hàm.
def _now() -> datetime:
    # Trả kết quả cho nơi gọi hàm.
    return datetime.now(timezone.utc)


# Định nghĩa hàm _aware và các bước xử lý của hàm.
def _aware(value: datetime | None) -> datetime | None:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if value is None:
        # Trả kết quả cho nơi gọi hàm.
        return None
    # Trả kết quả cho nơi gọi hàm.
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


# Định nghĩa hàm _to_uuid và các bước xử lý của hàm.
def _to_uuid(value: Any) -> uuid.UUID:
    """Legacy helper kept for any UUID-typed columns (id/replaced_by).
    user_id columns are VARCHAR(36) — bind them as plain strings."""
    # Trả kết quả cho nơi gọi hàm.
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


# ---------- Serializers ----------

def _public_avatar_url(user: User) -> str | None:
    """Expose stored data-URI avatars as a short cacheable URL."""
    raw = user.avatar_url
    if not raw:
        return None
    if raw.startswith("data:image/"):
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
        return f"/auth/users/{user.id}/avatar?v={digest}"
    return raw


def _is_self_avatar_url(user_id: str, value: str | None) -> bool:
    if not value:
        return False
    parsed = urlsplit(value.strip())
    return parsed.path.rstrip("/") == f"/auth/users/{user_id}/avatar"


# Định nghĩa hàm user_payload và các bước xử lý của hàm.
def user_payload(user: User) -> UserResponse:
    """Public user fields only; prefer a privileged role when one is assigned."""
    # Gán giá trị cho role_priority.
    role_priority = ("super_admin", "science_moderator", "community_manager", ROLE_CUSTOMER)
    # Gán giá trị cho assigned.
    assigned = {role.code for role in user.roles}
    # Gán giá trị cho primary_role.
    primary_role = next((code for code in role_priority if code in assigned), ROLE_CUSTOMER)
    # Trả kết quả cho nơi gọi hàm.
    return UserResponse(
        id=str(user.id),
        email=user.email,
        displayName=user.display_name,
        role=ROLE_TO_FRONTEND.get(primary_role, "CITIZEN"),
        emailVerified=user.is_verified,
        avatarUrl=_public_avatar_url(user),
        phone=user.phone,
        location=user.location,
    )


# Định nghĩa hàm admin_user_payload và các bước xử lý của hàm.
def admin_user_payload(user: User) -> AdminUserResponse:
    # Gán giá trị cho base.
    base = user_payload(user)
    # Trả kết quả cho nơi gọi hàm.
    return AdminUserResponse(
        **base.model_dump(),
        username=user.username,
        isActive=user.is_active,
        createdAt=user.created_at,
        updatedAt=user.updated_at,
    )


# ---------- Dependencies ----------

# Định nghĩa hàm ensure_default_roles và các bước xử lý của hàm.
def ensure_default_roles(db: Session) -> None:
    """Upsert the four system roles (defensive — SQL seed 03 owns them)."""
    # Duyệt lần lượt các phần tử qua (code, name, description).
    for code, name, description in SYSTEM_ROLES:
        # Gán giá trị cho role.
        role = db.scalar(select(Role).where(Role.code == code))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if role is None:
            # Gọi db.add để thực hiện bước xử lý.
            db.add(Role(code=code, name=name, description=description))
        else:
            # Gán giá trị cho role.name.
            role.name = name
            # Gán giá trị cho role.description.
            role.description = description
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()


# ---------- Domain helpers ----------

# Định nghĩa hàm _find_user_by_email và các bước xử lý của hàm.
def _find_user_by_email(db: Session, email: str) -> User | None:
    # Trả kết quả cho nơi gọi hàm.
    return db.scalar(select(User).where(User.email == email))


# Định nghĩa hàm _issue_token_pair và các bước xử lý của hàm.
def _issue_token_pair(
    db: Session,
    user: User,
    supersede: RefreshToken | None = None,
) -> TokenPairResponse:
    """Mint an access JWT plus a rotating refresh token (stored hashed).

    When ``supersede`` is given, that token is retired in favour of the
    new one and ``replaced_by`` links them (reuse-detection signal).
    """
    # Gán giá trị cho raw_refresh.
    raw_refresh = generate_opaque_token()
    # Gán giá trị cho token_id.
    token_id = uuid.uuid4()
    # Gọi db.add để thực hiện bước xử lý.
    db.add(
        RefreshToken(
            id=token_id,
            user_id=str(user.id),
            token_hash=hash_opaque_token(raw_refresh),
            expires_at=_now() + timedelta(days=config.REFRESH_TOKEN_TTL_DAYS),
        )
    )
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if supersede is not None:
        # Gán giá trị cho supersede.revoked_at.
        supersede.revoked_at = _now()
        # Gán giá trị cho supersede.replaced_by.
        supersede.replaced_by = token_id
    # Trả kết quả cho nơi gọi hàm.
    return TokenPairResponse(
        accessToken=create_access_token(str(user.id), user.session_version),
        refreshToken=raw_refresh,
        expiresIn=access_token_ttl_seconds(),
    )


# Định nghĩa hàm _issue_otp và các bước xử lý của hàm.
def _issue_otp(
    db: Session,
    *,
    email: str,
    purpose: str,
    background_tasks: BackgroundTasks,
    display_name: str = "",
) -> None:
    """Create/replace the (email, purpose) OTP row and queue the email."""
    # Gán giá trị cho code.
    code = generate_otp()
    # Gán giá trị cho now.
    now = _now()
    # Gán giá trị cho record.
    record = db.get(OtpCode, {"email": email, "purpose": purpose})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is None:
        # Gán giá trị cho record.
        record = OtpCode(email=email, purpose=purpose, code_hash="")
        # Gọi db.add để thực hiện bước xử lý.
        db.add(record)
    # Gán giá trị cho record.code_hash.
    record.code_hash = hash_otp(email, purpose, code)
    # Gán giá trị cho record.attempts.
    record.attempts = 0
    # Gán giá trị cho record.last_sent_at.
    record.last_sent_at = now
    # Gán giá trị cho record.expires_at.
    record.expires_at = now + timedelta(minutes=config.OTP_TTL_MINUTES)
    # Gán giá trị cho record.consumed_at.
    record.consumed_at = None

    # Gọi queue_otp_email để thực hiện bước xử lý.
    queue_otp_email(
        background_tasks,
        email=email,
        code=code,
        purpose=purpose,
        display_name=display_name,
    )


# Định nghĩa hàm _revoke_all_refresh_tokens và các bước xử lý của hàm.
def _revoke_all_refresh_tokens(db: Session, user_id) -> None:
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == str(user_id), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )


# Định nghĩa hàm _invalidate_all_sessions và các bước xử lý của hàm.
def _invalidate_all_sessions(db: Session, user: User) -> None:
    """Immediately invalidate access JWTs and revoke every refresh token."""
    # Cập nhật giá trị user.session_version.
    user.session_version += 1
    # Gọi _revoke_all_refresh_tokens để thực hiện bước xử lý.
    _revoke_all_refresh_tokens(db, user.id)


# Định nghĩa lớp CreateAdminUserRequest để nhóm dữ liệu và hành vi liên quan.
class CreateAdminUserRequest(BaseModel):
    # Gán giá trị cho username.
    username: str
    # Gán giá trị cho email.
    email: EmailStr
    # Gán giá trị cho displayName.
    displayName: str = Field(min_length=1, max_length=150)
    # Gán giá trị cho password.
    password: str = Field(min_length=8, max_length=128)
    # Gán giá trị cho roleCode.
    roleCode: Literal["science_moderator", "community_manager"]

    # Gán giá trị cho _normalize_username.
    _normalize_username = field_validator("username")(normalize_admin_username)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        # Trả kết quả cho nơi gọi hàm.
        return value.strip().lower()

    @field_validator("displayName")
    @classmethod
    def trim_name(cls, value: str) -> str:
        # Gán giá trị cho value.
        value = value.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not value:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError("Display name must not be blank")
        # Trả kết quả cho nơi gọi hàm.
        return value

# Định nghĩa lớp RoleAssignmentRequest để nhóm dữ liệu và hành vi liên quan.
class RoleAssignmentRequest(BaseModel):
    # Gán giá trị cho roleCode.
    roleCode: Literal["customer", "science_moderator", "community_manager"]

# Định nghĩa lớp RolePermissionsRequest để nhóm dữ liệu và hành vi liên quan.
class RolePermissionsRequest(BaseModel):
    # Gán giá trị cho permissionCodes.
    permissionCodes: list[str]

# ---------- Customer authentication ----------

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
# Định nghĩa hàm register và các bước xử lý của hàm.
def register(
    body: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    # Gọi validate_password_policy để thực hiện bước xử lý.
    validate_password_policy(body.password)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _find_user_by_email(db, body.email):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_EMAIL_TAKEN,
            "This email is already registered.",
            status_code=status.HTTP_409_CONFLICT,
        )

    # Gọi ensure_default_roles để thực hiện bước xử lý.
    ensure_default_roles(db)
    # Gán giá trị cho customer_role.
    customer_role = db.scalar(select(Role).where(Role.code == ROLE_CUSTOMER))

    # Gán giá trị cho user.
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        display_name=body.displayName,
        is_active=True,
        is_verified=False,
    )
    # Gọi db.add để thực hiện bước xử lý.
    db.add(user)
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()
    # Gọi db.add để thực hiện bước xử lý.
    db.add(UserRole(user_id=user.id, role_id=customer_role.id))

    # Gọi _issue_otp để thực hiện bước xử lý.
    _issue_otp(
        db,
        email=body.email,
        purpose="signup",
        background_tasks=background_tasks,
        display_name=body.displayName,
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(user)

    # Trả kết quả cho nơi gọi hàm.
    return RegisterResponse(userId=str(user.id))


# Định nghĩa hàm _login_session và các bước xử lý của hàm.
def _login_session(
    body: LoginRequest,
    db: Session,
):
    # Gán giá trị cho login_email.
    login_email = body.email.strip().lower()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if login_email == "the_admin":
        # Gán giá trị cho login_email.
        login_email = "the_admin@wildnote.local"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    elif login_email == config.BOOTSTRAP_ADMIN_USERNAME and config.BOOTSTRAP_ADMIN_EMAIL:
        # Gán giá trị cho login_email.
        login_email = config.BOOTSTRAP_ADMIN_EMAIL
    # Gán giá trị cho user.
    user = _find_user_by_email(db, login_email)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None or not verify_password(body.password, user.password_hash):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_INVALID_CREDENTIALS,
            "Email or password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    # Gán giá trị cho role_codes.
    role_codes = {role.code for role in user.roles}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ROLE_CUSTOMER not in role_codes:
        # Each web app has its own entry point and receives only its audience's sessions.
        raise ApiError(
            ERROR_INVALID_CREDENTIALS,
            "Email or password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not user.is_verified:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_EMAIL_NOT_VERIFIED,
            "Please verify your email first.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not user.is_active:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_ACCOUNT_DISABLED,
            "This account is inactive.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    # Gán giá trị cho tokens.
    tokens = _issue_token_pair(db, user)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return AuthSessionResponse(user=user_payload(user), tokens=tokens)


@router.post("/login", response_model=AuthSessionResponse)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db),
):
    # Trả kết quả cho nơi gọi hàm.
    return _login_session(body, db)


@system_admin_router.post("/auth/login", response_model=AuthSessionResponse)
def admin_login(
    body: AdminLoginRequest,
    db: Session = Depends(get_db),
):
    """Provisioned admins use username/password (or email/password); email is also for recovery."""
    # Gán giá trị cho user.
    user = db.scalar(
        select(User).where(
            or_(
                func.lower(User.username) == body.username.lower(),
                func.lower(User.email) == body.username.lower(),
            )
        )
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None or not verify_password(body.password, user.password_hash):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_INVALID_CREDENTIALS, "Username or password is incorrect.", 401)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not {r.code for r in user.roles}.intersection({ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_INVALID_CREDENTIALS, "Username or password is incorrect.", 401)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not user.is_active:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_ACCOUNT_DISABLED, "This account is inactive.", 403)
    # Gán giá trị cho tokens.
    tokens = _issue_token_pair(db, user)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return AuthSessionResponse(user=user_payload(user), tokens=tokens)

@router.post("/verify-otp", response_model=VerifyOtpResult)
def verify_otp(
    body: VerifyOtpRequest,
    db: Session = Depends(get_db),
):
    # Gán giá trị cho record.
    record = db.get(OtpCode, {"email": body.email, "purpose": body.purpose})

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is None or record.consumed_at is not None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_OTP_INVALID, "The code is incorrect.", 400)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _now() > _aware(record.expires_at):
        # Gọi db.delete để thực hiện bước xử lý.
        db.delete(record)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_OTP_EXPIRED, "The code has expired.", 400)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record.attempts >= config.OTP_MAX_ATTEMPTS:
        # Gọi db.delete để thực hiện bước xử lý.
        db.delete(record)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_TOO_MANY_ATTEMPTS, "Too many attempts.", 429)

    # Gán giá trị cho expected.
    expected = hash_otp(body.email, body.purpose, body.otp)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not hmac.compare_digest(record.code_hash, expected):
        # Cập nhật giá trị record.attempts.
        record.attempts += 1
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_OTP_INVALID, "The code is incorrect.", 400)

    # Code accepted — consume it.
    record.consumed_at = _now()

    # Gán giá trị cho user.
    user = _find_user_by_email(db, body.email)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "Account not found.", 404)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.purpose == "signup":
        # Gán giá trị cho user.is_verified.
        user.is_verified = True
        # Gán giá trị cho tokens.
        tokens = _issue_token_pair(db, user)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Gọi db.refresh để thực hiện bước xử lý.
        db.refresh(user)
        # Trả kết quả cho nơi gọi hàm.
        return VerifyOtpSessionResult(
            session=AuthSessionResponse(user=user_payload(user), tokens=tokens)
        )

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.purpose == "delete":
        # Gán giá trị cho raw_token.
        raw_token = generate_opaque_token()
        # Gọi db.add để thực hiện bước xử lý.
        db.add(
            AccountDeletionToken(
                user_id=str(user.id),
                token_hash=hash_opaque_token(raw_token),
                expires_at=_now() + timedelta(minutes=config.RESET_TOKEN_TTL_MINUTES),
            )
        )
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Trả kết quả cho nơi gọi hàm.
        return VerifyOtpDeleteResult(deletionToken=raw_token)

    # purpose == "reset"
    raw_token = generate_opaque_token()
    # Gọi db.add để thực hiện bước xử lý.
    db.add(
        PasswordResetToken(
            user_id=str(user.id),
            token_hash=hash_opaque_token(raw_token),
            expires_at=_now() + timedelta(minutes=config.RESET_TOKEN_TTL_MINUTES),
        )
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return VerifyOtpResetResult(resetToken=raw_token)


@router.post("/resend-otp", status_code=status.HTTP_200_OK)
def resend_otp(
    body: ResendOtpRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.purpose == "delete":
        # Deletion codes may only be requested by the authenticated owner.
        raise ApiError(ERROR_FORBIDDEN, "Use the account deletion confirmation flow.", 403)
    # Gán giá trị cho record.
    record = db.get(OtpCode, {"email": body.email, "purpose": body.purpose})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is not None:
        # Gán giá trị cho sent_at.
        sent_at = _aware(record.last_sent_at)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if sent_at and (_now() - sent_at).total_seconds() < config.RESEND_COOLDOWN_SECONDS:
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError(
                ERROR_RESEND_TOO_FAST,
                "Please wait before requesting another code.",
                429,
            )

    # Gán giá trị cho user.
    user = _find_user_by_email(db, body.email)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Reset flow never reveals whether the email exists.
        if body.purpose in ("reset", "delete"):
            # Trả kết quả cho nơi gọi hàm.
            return None
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "Account not found.", 404)

    # Gọi _issue_otp để thực hiện bước xử lý.
    _issue_otp(
        db,
        email=body.email,
        purpose=body.purpose,
        background_tasks=background_tasks,
        display_name=user.display_name,
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return None


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    body: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    # Gán giá trị cho user.
    user = _find_user_by_email(db, body.email)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Silent success — do not disclose whether the email is registered.
        return None

    record = db.get(OtpCode, {"email": body.email, "purpose": "reset"})
    if record is not None:
        sent_at = _aware(record.last_sent_at)
        if sent_at and (_now() - sent_at).total_seconds() < config.RESEND_COOLDOWN_SECONDS:
            # Silent cooldown: prevent SMTP flooding without leaking account existence
            # and without invalidating the still-valid OTP just sent.
            return None

    # Gọi _issue_otp để thực hiện bước xử lý.
    _issue_otp(
        db,
        email=body.email,
        purpose="reset",
        background_tasks=background_tasks,
        display_name=user.display_name,
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return None


@router.post("/me/delete-code", status_code=status.HTTP_200_OK)
def request_account_deletion_code(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Email a fresh confirmation code to the signed-in account owner."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if {role.code for role in current_user.roles}.intersection(
        {ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}
    ):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_FORBIDDEN, "Admin accounts cannot self-delete here.", 403)
    # Gán giá trị cho record.
    record = db.get(
        OtpCode,
        {"email": current_user.email, "purpose": "delete"},
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is not None:
        # Gán giá trị cho sent_at.
        sent_at = _aware(record.last_sent_at)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if sent_at and (_now() - sent_at).total_seconds() < config.RESEND_COOLDOWN_SECONDS:
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError(
                ERROR_RESEND_TOO_FAST,
                "Please wait before requesting another code.",
                429,
            )
    # Gọi _issue_otp để thực hiện bước xử lý.
    _issue_otp(
        db,
        email=current_user.email,
        purpose="delete",
        background_tasks=background_tasks,
        display_name=current_user.display_name,
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return None


@router.post("/refresh", response_model=TokenPairResponse)
def refresh(
    body: RefreshRequest,
    db: Session = Depends(get_db),
):
    # Gán giá trị cho token_hash.
    token_hash = hash_opaque_token(body.refreshToken)
    # Gán giá trị cho record.
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record.revoked_at is not None:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if record.replaced_by is not None:
            # Replay of a token retired by rotation → assume theft and
            # kill every active session (both access JWTs and refresh tokens).
            owner = db.get(User, str(record.user_id))
            if owner is not None:
                _invalidate_all_sessions(db, owner)
            else:
                _revoke_all_refresh_tokens(db, record.user_id)
            # Gọi db.commit để thực hiện bước xử lý.
            db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if _now() > _aware(record.expires_at):
        # Gán giá trị cho record.revoked_at.
        record.revoked_at = _now()
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    # Gán giá trị cho user.
    user = db.get(User, str(record.user_id))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None or not user.is_active:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_REFRESH_INVALID, "Session expired.", 400)

    # Rotation: retire the presented token and mint a new pair.
    tokens = _issue_token_pair(db, user, supersede=record)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return tokens


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    body: LogoutRequest,
    db: Session = Depends(get_db),
):
    # Gán giá trị cho token_hash.
    token_hash = hash_opaque_token(body.refreshToken)
    # Gán giá trị cho record.
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if record is not None and record.revoked_at is None:
        # Gán giá trị cho record.revoked_at.
        record.revoked_at = _now()
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    # Idempotent: an unknown/expired token still answers 200.
    return None


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    # Gọi validate_password_policy để thực hiện bước xử lý.
    validate_password_policy(body.newPassword)

    # Gán giá trị cho token_hash.
    token_hash = hash_opaque_token(body.resetToken)
    # Gán giá trị cho record.
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (
        record is None
        or record.used_at is not None
        or _now() > _aware(record.expires_at)
    ):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_RESET_TOKEN_INVALID,
            "This reset session has expired. Please start again.",
            400,
        )

    # Gán giá trị cho user.
    user = db.get(User, str(record.user_id))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_RESET_TOKEN_INVALID, "Reset session expired.", 400)

    # Gán giá trị cho user.password_hash.
    user.password_hash = hash_password(body.newPassword)
    # Gán giá trị cho record.used_at.
    record.used_at = _now()
    # A password change ends every existing session.
    _invalidate_all_sessions(db, user)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return None


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    # Trả kết quả cho nơi gọi hàm.
    return user_payload(current_user)


# Định nghĩa lớp AvatarBase64Request để nhóm dữ liệu và hành vi liên quan.
class AvatarBase64Request(BaseModel):
    # Gán giá trị cho dataUrl.
    dataUrl: str = Field(..., min_length=16, max_length=22_000_000)


# Định nghĩa hàm _detect_and_save_avatar và các bước xử lý của hàm.
def _detect_and_save_avatar(contents: bytes, current_user: User, db: Session) -> dict[str, str]:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not contents:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=415, detail="Uploaded file is empty")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(contents) > MAX_AVATAR_BYTES:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=413, detail="Profile photo must be 15 MB or smaller")

    # Nạp thành phần cần dùng: base64.
    import base64
    # Nạp thành phần cần dùng: io.
    import io
    # Nạp thành phần cần dùng: Image, ImageOps, UnidentifiedImageError.
    from PIL import Image, ImageOps, UnidentifiedImageError

    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho raw_img.
        raw_img = Image.open(io.BytesIO(contents))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if raw_img.format not in {"JPEG", "PNG", "WEBP"}:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError("Unsupported image format")
        # Gán giá trị cho img.
        img = ImageOps.exif_transpose(raw_img).convert("RGB")
        # Resize avatar chuẩn 256x256 tối ưu dung lượng lưu trữ trực tiếp trong PostgreSQL DB
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        # Gán giá trị cho buf.
        buf = io.BytesIO()
        # Gọi img.save để thực hiện bước xử lý.
        img.save(buf, format="JPEG", quality=85, optimize=True)
        # Gán giá trị cho compressed_bytes.
        compressed_bytes = buf.getvalue()
        # Gán giá trị cho b64_str.
        b64_str = base64.b64encode(compressed_bytes).decode("ascii")
        # Gán giá trị cho avatar_data_url.
        avatar_data_url = f"data:image/jpeg;base64,{b64_str}"
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(
            status_code=415,
            detail="The uploaded file is not a valid JPEG, PNG, or WebP image",
        ) from None

    # Gán giá trị cho previous_url.
    previous_url = current_user.avatar_url
    # Gán giá trị cho current_user.avatar_url.
    current_user.avatar_url = avatar_data_url
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(current_user)

    # Dọn dẹp file avatar cũ trên ổ cứng (nếu trước đây từng lưu ra disk)
    if previous_url and re.fullmatch(r"/auth/avatars/[a-f0-9]{32}\.(?:jpg|png|webp)", previous_url):
        # Gán giá trị cho previous_file.
        previous_file = AVATAR_DIR / previous_url.rsplit("/", 1)[1]
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if previous_file.is_file():
            # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
            try:
                # Gọi previous_file.unlink để thực hiện bước xử lý.
                previous_file.unlink()
            except Exception:
                # Giữ nhánh này mà không thực hiện thao tác.
                pass

    # Trả kết quả cho nơi gọi hàm.
    return {"avatarUrl": _public_avatar_url(current_user)}


@router.post("/me/avatar")
async def upload_my_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho contents.
    contents = await file.read(MAX_AVATAR_BYTES + 1)
    # Trả kết quả cho nơi gọi hàm.
    return _detect_and_save_avatar(contents, current_user, db)


@router.post("/me/avatar/base64")
def upload_my_avatar_base64(
    body: AvatarBase64Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Nạp thành phần cần dùng: base64.
    import base64

    # Gán giá trị cho raw.
    raw = body.dataUrl.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if raw.lower().startswith("data:") and "," in raw:
        # Gán giá trị cho raw.
        raw = raw.split(",", 1)[1]
    # Gán giá trị cho raw.
    raw = "".join(raw.split())
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho contents.
        contents = base64.b64decode(raw, validate=True)
    except Exception:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=415, detail="Invalid base64 image data")
    # Trả kết quả cho nơi gọi hàm.
    return _detect_and_save_avatar(contents, current_user, db)


@router.get("/avatars/{filename}")
def get_avatar(filename: str):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp)", filename):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Profile photo not found")
    # Gán giá trị cho path.
    path = AVATAR_DIR / filename
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not path.is_file():
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Profile photo not found")
    # Gán giá trị cho media_type.
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    # Trả kết quả cho nơi gọi hàm.
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "public, max-age=300"})


@router.get("/users/{user_id}/avatar")
def get_user_avatar(user_id: str, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None or not user.avatar_url:
        raise HTTPException(status_code=404, detail="Profile photo not found")
    raw = user.avatar_url
    match = re.fullmatch(r"data:(image/(?:jpeg|png|webp));base64,(.+)", raw, re.DOTALL)
    if match:
        media_type, b64_payload = match.group(1), match.group(2)
        try:
            image_bytes = base64.b64decode(b64_payload, validate=True)
        except Exception:
            raise HTTPException(status_code=404, detail="Profile photo not found") from None
        return Response(
            content=image_bytes,
            media_type=media_type,
            headers={"Cache-Control": "public, max-age=300"},
        )
    if re.fullmatch(r"/auth/avatars/[a-f0-9]{32}\.(?:jpg|png|webp)", raw):
        return get_avatar(raw.rsplit("/", 1)[1])
    raise HTTPException(status_code=404, detail="Profile photo not found")


@router.get("/me/permissions")
def get_my_permissions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if any(role.code == ROLE_SUPER_ADMIN for role in current_user.roles):
        if db.get_bind().dialect.name == "postgresql":
            all_rows = db.execute(text("SELECT DISTINCT code FROM auth.permissions ORDER BY code")).all()
            return {"permissionCodes": [row.code for row in all_rows]}
    # Gán giá trị cho rows.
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
    # Trả kết quả cho nơi gọi hàm.
    return {"permissionCodes": [row.code for row in rows]}


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only change their own profile fields.
    data = body.model_dump(exclude_unset=True)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "displayName" in data and data["displayName"] is not None:
        # Gán giá trị cho current_user.display_name.
        current_user.display_name = data["displayName"]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "avatarUrl" in data:
        incoming_avatar = data["avatarUrl"]
        if not (
            _is_self_avatar_url(str(current_user.id), incoming_avatar)
            and (current_user.avatar_url or "").startswith("data:image/")
        ):
            # Gán giá trị cho current_user.avatar_url.
            current_user.avatar_url = incoming_avatar
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "phone" in data:
        # Gán giá trị cho current_user.phone.
        current_user.phone = data["phone"]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "location" in data:
        # Gán giá trị cho current_user.location.
        current_user.location = data["location"]

    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(current_user)
    # Trả kết quả cho nơi gọi hàm.
    return user_payload(current_user)


# ---------- Admin: customer management ----------


@admin_router.post("", status_code=status.HTTP_201_CREATED)
def create_admin_user(
    body: CreateAdminUserRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create an admin username and password, with an email for OTP recovery."""
    # Gọi validate_password_policy để thực hiện bước xử lý.
    validate_password_policy(body.password)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if db.scalar(select(User.id).where(func.lower(User.email) == body.email)):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_EMAIL_TAKEN, "This email is already registered.", status_code=409)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if db.scalar(select(User.id).where(func.lower(User.username) == body.username)):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("USERNAME_TAKEN", "This username is already in use.", 409)
    # Gán giá trị cho role.
    role = db.scalar(select(Role).where(Role.code == body.roleCode))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if role is None:
        # Gọi ensure_default_roles để thực hiện bước xử lý.
        ensure_default_roles(db)
        # Gán giá trị cho role.
        role = db.scalar(select(Role).where(Role.code == body.roleCode))
    # Gán giá trị cho user.
    user = User(
        username=body.username,
        email=body.email,
        password_hash=hash_password(body.password),
        display_name=body.displayName,
        is_active=True,
        is_verified=False,
    )
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gọi db.add để thực hiện bước xử lý.
        db.add(user)
        # Gọi db.flush để thực hiện bước xử lý.
        db.flush()
        # Gọi db.add để thực hiện bước xử lý.
        db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=admin.id))
        # Gọi db.add để thực hiện bước xử lý.
        db.add(AdminAuditLog(actor_user_id=admin.id, target_user_id=user.id,
                            action_code="admin.account.created",
                            payload={"roleCode": body.roleCode, "username": body.username}))
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    except IntegrityError:
        # Gọi db.rollback để thực hiện bước xử lý.
        db.rollback()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("ACCOUNT_CONFLICT", "Username or recovery email is already in use.", 409) from None
    # Trả kết quả cho nơi gọi hàm.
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
    _: User = Depends(require_permissions("auth.users.view", "auth.users.manage")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho stmt.
    stmt = select(User).order_by(User.created_at.desc())
    # Gán giá trị cho count_stmt.
    count_stmt = select(func.count(User.id))

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if q:
        # Gán giá trị cho pattern.
        pattern = f"%{q.strip()}%"
        # Gán giá trị cho condition.
        condition = (
            or_(
                User.email.ilike(pattern),
                User.username.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )
        # Gán giá trị cho stmt.
        stmt = stmt.where(condition)
        # Gán giá trị cho count_stmt.
        count_stmt = count_stmt.where(condition)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if active is not None:
        # Gán giá trị cho stmt.
        stmt = stmt.where(User.is_active == active)
        # Gán giá trị cho count_stmt.
        count_stmt = count_stmt.where(User.is_active == active)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if roleCode:
        # Gán giá trị cho stmt.
        stmt = stmt.where(User.roles.any(Role.code == roleCode))
        # Gán giá trị cho count_stmt.
        count_stmt = count_stmt.where(User.roles.any(Role.code == roleCode))

    # Gán giá trị cho users.
    users = db.scalars(stmt.offset(offset).limit(limit)).unique().all()
    # Gán giá trị cho total.
    total = db.scalar(count_stmt) or 0

    # Trả kết quả cho nơi gọi hàm.
    return {
        "items": [admin_user_payload(user).model_dump() for user in users],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@admin_router.get("/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: str,
    _: User = Depends(require_permissions("auth.users.view", "auth.users.manage")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    # Trả kết quả cho nơi gọi hàm.
    return admin_user_payload(user)


@admin_router.patch("/{user_id}", response_model=AdminUserResponse)
def admin_update_user(
    user_id: str,
    body: AdminUserUpdateRequest,
    admin: User = Depends(require_permissions("auth.users.manage")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.displayName is not None:
        # Gán giá trị cho user.display_name.
        user.display_name = body.displayName
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "avatarUrl" in body.model_fields_set:
        if not (
            _is_self_avatar_url(str(user.id), body.avatarUrl)
            and (user.avatar_url or "").startswith("data:image/")
        ):
            # Gán giá trị cho user.avatar_url.
            user.avatar_url = body.avatarUrl

    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(user)
    # Trả kết quả cho nơi gọi hàm.
    return admin_user_payload(user)


@admin_router.post("/{user_id}/deactivate", status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_permissions("auth.users.manage")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user.id == admin.id:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_UNKNOWN,
            "Admin cannot deactivate their own account",
            400,
        )

    # Gán giá trị cho user.is_active.
    user.is_active = False
    # Gọi _invalidate_all_sessions để thực hiện bước xử lý.
    _invalidate_all_sessions(db, user)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return {"message": "User deactivated", "userId": str(user.id)}


@admin_router.post("/{user_id}/activate", status_code=status.HTTP_200_OK)
def activate_user(
    user_id: str,
    _: User = Depends(require_permissions("auth.users.manage")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)

    # Gán giá trị cho user.is_active.
    user.is_active = True
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return {"message": "User activated", "userId": str(user.id)}


# Định nghĩa hàm _permanently_delete_user và các bước xử lý của hàm.
def _permanently_delete_user(
    db: Session,
    user: User,
    *,
    actor_user_id: str | None,
) -> dict[str, Any]:
    """Delete an account and its owned records in one transaction."""
    # Gán giá trị cho uid.
    uid = str(user.id)
    # Gán giá trị cho email.
    email = user.email
    # Gán giá trị cho role_codes.
    role_codes = sorted(role.code for role in user.roles)

    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(RefreshToken).where(RefreshToken.user_id == uid))
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == uid))
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(AccountDeletionToken).where(AccountDeletionToken.user_id == uid))
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(OAuthAccount).where(OAuthAccount.user_id == uid))
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(OtpCode).where(OtpCode.email == email))

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if db.get_bind().dialect.name == "postgresql":
        # User-owned data spans multiple service schemas in the shared DB.
        # Delete child rows before parent rows to satisfy all foreign keys.
        for stmt in (
            "DELETE FROM auth.api_tokens WHERE user_id = :uid",
            "DELETE FROM community.post_reactions WHERE user_id = CAST(:uid AS uuid) OR post_id IN (SELECT id FROM community.posts WHERE author_user_id = CAST(:uid AS uuid))",
            "UPDATE community.comments SET parent_comment_id = NULL WHERE parent_comment_id IN (SELECT id FROM community.comments WHERE author_user_id = CAST(:uid AS uuid) OR post_id IN (SELECT id FROM community.posts WHERE author_user_id = CAST(:uid AS uuid)))",
            "DELETE FROM community.comments WHERE author_user_id = CAST(:uid AS uuid) OR post_id IN (SELECT id FROM community.posts WHERE author_user_id = CAST(:uid AS uuid))",
            "DELETE FROM community.post_media WHERE post_id IN (SELECT id FROM community.posts WHERE author_user_id = CAST(:uid AS uuid))",
            "DELETE FROM community.posts WHERE author_user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.journal_entries WHERE journal_id IN (SELECT id FROM community.field_journals WHERE owner_user_id = CAST(:uid AS uuid))",
            "DELETE FROM community.field_journals WHERE owner_user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.event_participants WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.challenge_participants WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.user_badges WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.xp_transactions WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.user_xp WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM community.support_tickets WHERE user_id = :uid",
            "DELETE FROM community.content_reports WHERE reporter_user_id = :uid",
            "DELETE FROM biodiversity.moderation_actions WHERE moderator_user_id = CAST(:uid AS uuid) OR observation_id IN (SELECT id FROM biodiversity.observations WHERE user_id = CAST(:uid AS uuid))",
            "DELETE FROM biodiversity.observation_media WHERE observation_id IN (SELECT id FROM biodiversity.observations WHERE user_id = CAST(:uid AS uuid))",
            "DELETE FROM biodiversity.observations WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM biodiversity.species_proposals WHERE proposed_by = :uid",
            "DELETE FROM ai_vision.scan_feedback WHERE user_id = CAST(:uid AS uuid) OR scan_id IN (SELECT id FROM ai_vision.scans WHERE user_id = CAST(:uid AS uuid))",
            "DELETE FROM ai_vision.scan_predictions WHERE scan_id IN (SELECT id FROM ai_vision.scans WHERE user_id = CAST(:uid AS uuid))",
            "DELETE FROM ai_vision.scans WHERE user_id = CAST(:uid AS uuid)",
            "DELETE FROM chatbot.message_feedback WHERE user_id = CAST(:uid AS uuid) OR message_id IN (SELECT id FROM chatbot.messages WHERE conversation_id IN (SELECT id FROM chatbot.conversations WHERE user_id = CAST(:uid AS uuid)))",
            "DELETE FROM chatbot.messages WHERE conversation_id IN (SELECT id FROM chatbot.conversations WHERE user_id = CAST(:uid AS uuid))",
            "DELETE FROM chatbot.conversations WHERE user_id = CAST(:uid AS uuid)",
        ):
            # Gọi db.execute để thực hiện bước xử lý.
            db.execute(text(stmt), {"uid": uid})

        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            text("UPDATE auth.admin_audit_log SET actor_user_id = NULL WHERE actor_user_id = :uid"),
            {"uid": uid},
        )
        db.execute(
            text("UPDATE auth.admin_audit_log SET target_user_id = NULL WHERE target_user_id = :uid"),
            {"uid": uid},
        )
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(text("DELETE FROM auth.users WHERE id = :uid"), {"uid": uid})
        # Gọi db.execute để thực hiện bước xử lý.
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
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(delete(UserRole).where(UserRole.user_id == uid))
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            update(AdminAuditLog)
            .where(AdminAuditLog.actor_user_id == uid)
            .values(actor_user_id=None)
        )
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            update(AdminAuditLog)
            .where(AdminAuditLog.target_user_id == uid)
            .values(target_user_id=None)
        )
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(delete(User).where(User.id == uid))
        # Gọi db.add để thực hiện bước xử lý.
        db.add(
            AdminAuditLog(
                actor_user_id=actor_user_id,
                action_code="user.deleted",
                payload={"userId": uid, "email": email, "roleCodes": role_codes},
            )
        )

    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return {"deleted": True, "userId": uid, "email": email, "roleCodes": role_codes}


@admin_router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Permanently remove an account (super admin only)."""
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if str(user.id) == str(admin.id):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "You cannot delete your own account.", 400)

    # Trả kết quả cho nơi gọi hàm.
    return _permanently_delete_user(db, user, actor_user_id=str(admin.id))


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    body: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete the signed-in customer after email OTP confirmation."""
    # Gán giá trị cho role_codes.
    role_codes = {role.code for role in current_user.roles}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ROLE_CUSTOMER not in role_codes or role_codes.intersection(
        {ROLE_SUPER_ADMIN, "science_moderator", "community_manager"}
    ):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_FORBIDDEN, "Admin accounts cannot self-delete here.", 403)

    # Gán giá trị cho record.
    record = db.scalar(
        select(AccountDeletionToken).where(
            AccountDeletionToken.token_hash == hash_opaque_token(body.deletionToken)
        )
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (
        record is None
        or record.user_id != str(current_user.id)
        or record.used_at is not None
        or _now() > _aware(record.expires_at)
    ):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("DELETE_TOKEN_INVALID", "Deletion confirmation has expired.", 400)

    # Gán giá trị cho record.used_at.
    record.used_at = _now()
    # Trả kết quả cho nơi gọi hàm.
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
    # Gán giá trị cho total_users.
    total_users = db.scalar(select(func.count(User.id))) or 0
    # Gán giá trị cho active_users.
    active_users = db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    # Gán giá trị cho species_count.
    species_count = db.execute(text("SELECT count(*) FROM biodiversity.species")).scalar_one()
    # Gán giá trị cho observation_count.
    observation_count = db.execute(text("SELECT count(*) FROM biodiversity.observations")).scalar_one()
    # Gán giá trị cho pending_observations.
    pending_observations = db.execute(
        text("SELECT count(*) FROM biodiversity.observations WHERE status = 'pending'")
    ).scalar_one()
    # Gán giá trị cho pending_proposals.
    pending_proposals = db.execute(
        text("SELECT count(*) FROM biodiversity.species_proposals WHERE status = 'pending'")
    ).scalar_one()
    # Gán giá trị cho active_posts.
    active_posts = db.execute(
        text("SELECT count(*) FROM community.posts WHERE status = 'active'")
    ).scalar_one()
    # Gán giá trị cho scan_count.
    scan_count = db.execute(text("SELECT count(*) FROM ai_vision.scans")).scalar_one()

    # Gán giá trị cho monthly_rows.
    monthly_rows = db.execute(
        text(
            """SELECT date_trunc('month', created_at)::date AS month, count(*) AS users
               FROM auth.users
               WHERE created_at >= date_trunc('month', now()) - interval '5 months'
               GROUP BY 1 ORDER BY 1"""
        )
    ).all()
    # Gán giá trị cho monthly_counts.
    monthly_counts = {row.month: row.users for row in monthly_rows}
    # Gán giá trị cho current_month.
    current_month = datetime.now(timezone.utc).date().replace(day=1)
    # Gán giá trị cho new_users.
    new_users = []
    # Duyệt lần lượt các phần tử qua months_ago.
    for months_ago in range(5, -1, -1):
        # Gán giá trị cho month_index.
        month_index = current_month.month - 1 - months_ago
        # Gán giá trị cho year.
        year = current_month.year + month_index // 12
        # Gán giá trị cho month.
        month = month_index % 12 + 1
        # Gán giá trị cho month_start.
        month_start = current_month.replace(year=year, month=month)
        # Gọi new_users.append để thực hiện bước xử lý.
        new_users.append(
            {
                "month": month_start.strftime("%b"),
                "users": monthly_counts.get(month_start, 0),
            }
        )

    # Gán giá trị cho species_rows.
    species_rows = db.execute(
        text(
            """SELECT COALESCE(NULLIF(conservation_status, ''), 'Unclassified') AS name,
                      count(*) AS value
               FROM biodiversity.species
               GROUP BY 1 ORDER BY value DESC, name"""
        )
    ).all()
    # Gán giá trị cho species_colors.
    species_colors = ("#97bf04", "#4b8f5a", "#d99b24", "#cf5a4a", "#6e8aa6", "#9d81b5")
    # Gán giá trị cho species.
    species = [
        {"name": row.name, "value": row.value, "color": species_colors[index % len(species_colors)]}
        for index, row in enumerate(species_rows)
    ]

    # Gán giá trị cho activity_rows.
    activity_rows = db.execute(
        text(
            """SELECT a.id,
                      COALESCE(actor.display_name, 'System Admin') AS actor_name,
                      COALESCE(actor.email, '') AS actor_email,
                      a.action_code, COALESCE(target.display_name, a.target_user_id, '') AS target,
                      a.created_at
               FROM auth.admin_audit_log a
               LEFT JOIN auth.users actor ON actor.id = a.actor_user_id
               LEFT JOIN auth.users target ON target.id = a.target_user_id
               ORDER BY a.created_at DESC LIMIT 10"""
        )
    ).all()
    # Gán giá trị cho activity.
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

    # Trả kết quả cho nơi gọi hàm.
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
def list_system_roles(_: User = Depends(require_permissions("auth.roles.assign")), db: Session = Depends(get_db)):
    # Gán giá trị cho rows.
    rows = db.execute(
        select(Role, func.count(UserRole.user_id))
        .outerjoin(UserRole, UserRole.role_id == Role.id)
        .group_by(Role.id)
        .order_by(Role.code)
    ).all()
    # Trả kết quả cho nơi gọi hàm.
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
def list_system_permissions(_: User = Depends(require_permissions("auth.roles.assign")), db: Session = Depends(get_db)):
    """Permission catalogue plus which roles hold each permission (RBAC matrix)."""
    # Gán giá trị cho rows.
    rows = db.execute(
        text(
            """SELECT p.code, p.service_name, p.description, r.code AS role_code
               FROM auth.permissions p
               LEFT JOIN auth.role_permissions rp ON rp.permission_id = p.id
               LEFT JOIN auth.roles r ON r.id = rp.role_id
               ORDER BY p.service_name, p.code"""
        )
    ).all()
    # Gán giá trị cho permissions.
    permissions: dict[str, dict[str, Any]] = {}
    # Duyệt lần lượt các phần tử qua (code, service_name, description, role_code).
    for code, service_name, description, role_code in rows:
        # Gán giá trị cho entry.
        entry = permissions.setdefault(
            code,
            {"code": code, "serviceName": service_name, "description": description, "roles": []},
        )
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if role_code and role_code not in entry["roles"]:
            # Gọi entry['roles'].append để thực hiện bước xử lý.
            entry["roles"].append(role_code)
    # Trả kết quả cho nơi gọi hàm.
    return {"items": list(permissions.values())}


@system_admin_router.put("/roles/{role_code}/permissions")
def update_role_permissions(
    role_code: str,
    body: RolePermissionsRequest,
    admin: User = Depends(require_permissions("auth.roles.assign")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho role.
    role = db.scalar(select(Role).where(Role.code == role_code))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if role is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "Role not found.", 404)

    # Gán giá trị cho permission_codes.
    permission_codes = sorted(set(body.permissionCodes))
    # Gán giá trị cho rows.
    rows = db.execute(
        text("SELECT id, code FROM auth.permissions WHERE code = ANY(:codes)"),
        {"codes": permission_codes},
    ).all()
    # Gán giá trị cho found_codes.
    found_codes = {row.code for row in rows}
    # Gán giá trị cho missing_codes.
    missing_codes = sorted(set(permission_codes) - found_codes)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if missing_codes:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_UNKNOWN,
            f"Unknown permission code(s): {', '.join(missing_codes)}",
            422,
        )

    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(text("DELETE FROM auth.role_permissions WHERE role_id = :role_id"), {"role_id": role.id})
    # Duyệt lần lượt các phần tử qua row.
    for row in rows:
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            text(
                """INSERT INTO auth.role_permissions (role_id, permission_id)
                   VALUES (:role_id, :permission_id)"""
            ),
            {"role_id": role.id, "permission_id": row.id},
        )
    # Gọi db.execute để thực hiện bước xử lý.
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
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return {"roleCode": role_code, "permissionCodes": permission_codes}


@system_admin_router.get("/audit")
def list_admin_audit(
    limit: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permissions("auth.roles.assign")),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho rows.
    rows = db.execute(
        text(
            """SELECT a.id, a.action_code, a.payload, a.created_at,
                      COALESCE(actor.display_name, 'System Admin') AS actor_name
               FROM auth.admin_audit_log a
               LEFT JOIN auth.users actor ON actor.id = a.actor_user_id
               ORDER BY a.created_at DESC LIMIT :limit"""
        ),
        {"limit": limit},
    ).all()
    # Trả kết quả cho nơi gọi hàm.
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
    # Gán giá trị cho user.
    user = db.get(User, user_id)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "User not found.", 404)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user.id == admin.id and any(r.code == ROLE_SUPER_ADMIN for r in user.roles):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_FORBIDDEN, "You cannot remove your own Super Admin role.", 403)
    if body.roleCode != ROLE_CUSTOMER and not user.is_verified and not user.username:
        raise ApiError(ERROR_UNKNOWN, "Verify this user's email before granting an admin role.", 409)
    if body.roleCode != ROLE_CUSTOMER and not user.username:
        base_username = re.sub(r"[^a-z0-9._-]+", "", user.email.split("@")[0].lower()).strip("._-")
        if len(base_username) < 3:
            base_username = f"admin.{base_username or 'user'}"
        candidate = base_username[:45]
        suffix = 1
        while db.scalar(select(User.id).where(func.lower(User.username) == candidate)):
            candidate = f"{base_username[:40]}.{suffix}"
            suffix += 1
        user.username = candidate
    # Gán giá trị cho role.
    role = db.scalar(select(Role).where(Role.code == body.roleCode))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if role is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(ERROR_UNKNOWN, "Role not found.", 404)
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(delete(UserRole).where(UserRole.user_id == user.id))
    # Gọi db.add để thực hiện bước xử lý.
    db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=admin.id))
    # Gọi db.execute để thực hiện bước xử lý.
    db.execute(
        text("INSERT INTO auth.admin_audit_log (actor_user_id, target_user_id, action_code, payload) VALUES (:actor, :target, 'user.role.assigned', CAST(:payload AS jsonb))"),
        {"actor": str(admin.id), "target": str(user.id), "payload": '{"roleCode":"' + body.roleCode + '"}'},
    )
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gọi db.expire để thực hiện bước xử lý.
    db.expire(user, ["roles"])
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(user)
    # Trả kết quả cho nơi gọi hàm.
    return admin_user_payload(user)
# ---------- Initial admin setup ----------

# Định nghĩa hàm bootstrap_admin và các bước xử lý của hàm.
def bootstrap_admin(db: Session) -> None:
    """Create the first super admin if credentials are configured.

    Idempotent on BOTH email and username: a pre-existing account that
    owns the bootstrap username (but a different email) must be left
    alone instead of triggering a unique-constraint crash at startup.
    """
    # Gán giá trị cho email.
    email = config.BOOTSTRAP_ADMIN_EMAIL
    # Gán giá trị cho password.
    password = config.BOOTSTRAP_ADMIN_PASSWORD

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not email or not password:
        # Trả kết quả cho nơi gọi hàm.
        return

    # Gán giá trị cho existing.
    existing = _find_user_by_email(db, email)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if existing is not None:
        # Trả kết quả cho nơi gọi hàm.
        return

    # Gán giá trị cho username.
    username = normalize_admin_username(config.BOOTSTRAP_ADMIN_USERNAME)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if db.scalar(select(User).where(User.username == username)) is not None:
        # Trả kết quả cho nơi gọi hàm.
        return

    # Gọi ensure_default_roles để thực hiện bước xử lý.
    ensure_default_roles(db)
    # Gán giá trị cho admin_role.
    admin_role = db.scalar(select(Role).where(Role.code == ROLE_SUPER_ADMIN))

    # Gán giá trị cho admin_user.
    admin_user = User(
        username=normalize_admin_username(config.BOOTSTRAP_ADMIN_USERNAME),
        email=email,
        password_hash=hash_password(password),
        display_name=config.BOOTSTRAP_ADMIN_NAME,
        is_active=True,
        is_verified=True,
    )
    # Gọi db.add để thực hiện bước xử lý.
    db.add(admin_user)
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()
    # Gọi db.add để thực hiện bước xử lý.
    db.add(UserRole(user_id=admin_user.id, role_id=admin_role.id))
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
