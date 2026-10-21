# Microservice Module: routes/auth.py
# Kết hợp giữa feature/auth-service và origin/main:
# - feature/auth-service: login JSON (frontend Wildnote), rate limiting,
#   quy tắc is_internal_admin, GET /auth/me kèm permissions RBAC,
#   endpoint tham chiếu science/community.
# - origin/main: register, OAuth2 form login (Swagger), PATCH /auth/me,
#   admin_router quản lý user, ensure_default_roles, bootstrap_admin.
#
# POST /auth/login nhận CẢ JSON lẫn application/x-www-form-urlencoded
# để không phá bất kỳ client nào của hai phía.

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field, ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import (
    CurrentUser,
    get_current_user as get_current_user_rbac,
    require_permission,
)
from app.core.rate_limit import login_rate_limiter
from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.db import repo
from app.db.models_user import Role, User, UserRole


router = APIRouter(prefix="/auth", tags=["Authentication"])
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Các vai trò Admin nội bộ do quản trị viên cấp phát thủ công.
# super_admin KHÔNG nằm trong danh sách: không được tự cấp qua script Admin.
ADMIN_ROLE_CODES = frozenset({
    "science_moderator",
    "community_manager",
})


# ---------- Schemas của feature/auth-service ----------

class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    display_name: str
    roles: list[str]


class MeResponse(BaseModel):
    # Superset của cả hai phía:
    # - user_id/permissions: feature/auth-service
    # - id/avatar_url/is_active/is_verified/created_at/updated_at: origin/main
    user_id: UUID
    id: UUID
    email: str
    display_name: str
    avatar_url: str | None = None
    is_active: bool
    is_verified: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None
    roles: list[str]
    permissions: list[str]


# ---------- Schemas của origin/main ----------

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=150)


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=150)
    avatar_url: str | None = None


class AdminUserUpdateRequest(ProfileUpdateRequest):
    is_active: bool | None = None
    is_verified: bool | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Helpers của origin/main ----------

def user_payload(user: User) -> dict:
    """Return public user fields only; never return password_hash."""
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "roles": [role.code for role in user.roles],
    }


# ---------- Kiểm tra cấu hình RBAC (thay ensure_default_roles cũ) ----------

# 4 role đã seed trong PostgreSQL bởi infrastructure/postgres/sql/03_seed_rbac_v1_2.sql
REQUIRED_ROLE_CODES: tuple[str, ...] = (
    "customer",
    "science_moderator",
    "community_manager",
    "super_admin",
)


def verify_required_roles(db: Session) -> None:
    """Kiểm tra 4 role RBAC bắt buộc đã tồn tại trong PostgreSQL.

    KHÔNG tạo/không chèn role nào (không tự tạo role Admin khi khởi động,
    không tự cấp quyền cho tài khoản). Nếu thiếu -> raise RuntimeError
    với thông điệp cấu hình rõ ràng.
    """
    existing = set(db.scalars(
        select(Role.code).where(Role.code.in_(REQUIRED_ROLE_CODES))
    ).all())

    missing = [code for code in REQUIRED_ROLE_CODES if code not in existing]
    if missing:
        raise RuntimeError(
            "CẤU HÌNH RBAC THIẾU ROLE: "
            f"{missing}. "
            "Hãy seed lại RBAC bằng "
            "infrastructure/postgres/sql/03_seed_rbac_v1_2.sql "
            "(Auth Service không tự tạo role)."
        )


def _require_role(db: Session, role_code: str) -> Role:
    """Lấy role đã seed từ DB; thiếu -> lỗi cấu hình rõ ràng (không tạo mới)."""
    role = db.scalar(select(Role).where(Role.code == role_code))
    if role is None:
        raise RuntimeError(
            f"CẤU HÌNH RBAC THIẾU ROLE '{role_code}'. "
            "Chạy infrastructure/postgres/sql/03_seed_rbac_v1_2.sql "
            "trước khi sử dụng chức năng này."
        )
    return role


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    """Xác thực JWT cho các route của origin/main (trả về ORM User).

    decode_access_token bên feature/auth-service ném TokenError
    thay vì trả None -> phải bắt ở đây để trả 401 đúng chuẩn.
    """
    try:
        payload = decode_access_token(token)
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, payload["sub"])

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if not any(role.code == "admin" for role in current_user.roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission required",
        )

    return current_user


# ---------- POST /auth/login (hợp nhất hai phía) ----------

def _rate_limit_key(email: str, request: Request) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{email}|{client_host}"


async def _read_login_credentials(request: Request) -> LoginRequest:
    """Đọc email/mật khẩu từ JSON (frontend) hoặc OAuth2 form (Swagger)."""
    content_type = (
        request.headers.get("content-type") or ""
    ).split(";")[0].strip().lower()

    if content_type in (
        "application/x-www-form-urlencoded",
        "multipart/form-data",
    ):
        # OAuth2PasswordRequestForm dùng "username" cho email
        form = await request.form()
        raw_email = form.get("username") or form.get("email") or ""
        raw_password = form.get("password") or ""
    else:
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Nội dung yêu cầu không phải JSON hợp lệ",
            )
        if not isinstance(body, dict):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Body phải là JSON object",
            )
        raw_email = body.get("email") or body.get("username") or ""
        raw_password = body.get("password") or ""

    try:
        return LoginRequest(
            email=str(raw_email).strip().lower(),
            password=str(raw_password),
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email hoặc mật khẩu không hợp lệ",
        ) from exc


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    db: Session = Depends(get_db),
):
    # 1. Chuẩn hóa email (JSON: {email, password}; form: username/password)
    data = await _read_login_credentials(request)
    email = data.email
    rate_key = _rate_limit_key(email, request)

    # 2. Chống brute-force: chặn tạm khi đăng nhập sai quá nhiều lần
    if login_rate_limiter.is_blocked(rate_key):
        wait = login_rate_limiter.remaining_seconds(rate_key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Đăng nhập sai quá nhiều lần. "
                f"Vui lòng thử lại sau {wait} giây"
            ),
        )

    # 3. Tìm tài khoản trong PostgreSQL
    user = repo.find_user_by_email(db, email)

    # 4. Kiểm tra email và mật khẩu
    if user is None or not verify_password(
        data.password,
        user.password_hash,
    ):
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không chính xác",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 5. Kiểm tra tài khoản đã kích hoạt chưa
    if not user.is_active:
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản chưa được kích hoạt",
        )

    # 6. Lấy vai trò thật từ database (một lần duy nhất)
    roles = repo.get_user_roles(db, user.id)

    # 7. Quy tắc xác minh danh tính theo loại tài khoản:
    # - Người dùng thường: bắt buộc đã xác minh email.
    # - Admin nội bộ: được cấp phát thủ công, được đánh dấu
    #   is_internal_admin trong database -> không cần xác minh email.
    if not user.is_verified and not user.is_internal_admin:
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email chưa được xác minh",
        )

    # Admin nội bộ phải còn ít nhất một vai trò Admin hợp lệ.
    if user.is_internal_admin and not ADMIN_ROLE_CODES.intersection(roles):
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản Admin nội bộ không còn vai trò hợp lệ",
        )

    # 8. Tạo JWT Access Token
    token = create_access_token(user.id)

    # Đăng nhập thành công -> mở lại bộ đếm rate limit
    login_rate_limiter.reset(rate_key)

    # 9. Trả kết quả (superset: đủ cho cả Swagger OAuth2 lẫn Frontend)
    return LoginResponse(
        access_token=token,
        user_id=user.id,
        display_name=user.display_name,
        roles=roles,
    )


# ---------- Customer authentication (origin/main) ----------

@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
def register(
    body: RegisterRequest,
    db: Session = Depends(get_db),
):
    email = str(body.email).lower().strip()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    try:
        # Chỉ DÙNG role customer đã seed trong PostgreSQL;
        # KHÔNG tạo role nào trong lúc đăng ký (xem _require_role).
        customer_role = _require_role(db, "customer")

        user = User(
            email=email,
            password_hash=hash_password(body.password),
            display_name=body.display_name.strip(),
            # KHÔNG tự xác minh email: customer mới đăng ký luôn
            # is_verified=false. Service_auth CHƯA có kênh xác minh email
            # -> tài khoản này sẽ bị /auth/login từ chối (403) cho đến khi
            # có quy trình xác minh hợp lệ. Đây là giới hạn hiện tại,
            # KHÔNG tạo cơ chế xác minh giả.
            # is_internal_admin luôn false: cột này chỉ script
            # scripts/provision_admin.py mới được đặt true.
            is_verified=False,
        )
        db.add(user)
        db.flush()

        db.add(
            UserRole(
                user_id=user.id,
                role_id=customer_role.id,
            )
        )
        db.commit()
        db.refresh(user)
        return user_payload(user)

    except Exception:
        db.rollback()
        raise


@router.get("/me", response_model=MeResponse)
def read_me(
    current_user: CurrentUser = Depends(get_current_user_rbac),
    db: Session = Depends(get_db),
):
    """Thông tin người dùng hiện tại + quyền thật từ database.

    - roles/permissions: đọc từ RBAC trong PostgreSQL (feature/auth-service).
    - avatar/is_active/is_verified/timestamps: khớp user_payload (origin/main).
    """
    db_user = repo.get_user_by_id(db, current_user.id)

    return MeResponse(
        user_id=current_user.id,
        id=current_user.id,
        email=current_user.email,
        display_name=current_user.display_name,
        avatar_url=db_user.avatar_url if db_user else None,
        is_active=db_user.is_active if db_user else False,
        is_verified=db_user.is_verified if db_user else False,
        created_at=db_user.created_at if db_user else None,
        updated_at=db_user.updated_at if db_user else None,
        roles=sorted(current_user.roles),
        permissions=sorted(current_user.permissions),
    )


@router.patch("/me")
def update_my_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only change their own profile fields.
    # ProfileUpdateRequest chỉ chứa display_name/avatar_url
    # -> KHÔNG thể tự thay đổi is_active/is_verified/is_internal_admin.
    data = body.model_dump(exclude_unset=True)

    for field, value in data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return user_payload(current_user)


# ---------------------------------------------------------------------------
# Endpoint tham chiếu RBAC (chỉ trả metadata, không CRUD giả).
# Mục đích: (1) kiểm thử phân quyền backend, (2) làm mẫu để các
# microservice khác (biodiversity, community) tích hợp dependency
# require_permission() từ service_auth.
# ---------------------------------------------------------------------------

@router.get("/admin/science/overview")
def science_overview(
    user: CurrentUser = Depends(
        require_permission("biodiversity.observations.review")
    ),
):
    """Chỉ science_moderator (hoặc super_admin) mới gọi được."""
    return {
        "ok": True,
        "scope": "science",
        "user_id": user.id,
        "permission": "biodiversity.observations.review",
    }


@router.get("/admin/community/overview")
def community_overview(
    user: CurrentUser = Depends(
        require_permission("community.posts.moderate")
    ),
):
    """Chỉ community_manager (hoặc super_admin) mới gọi được."""
    return {
        "ok": True,
        "scope": "community",
        "user_id": user.id,
        "permission": "community.posts.moderate",
    }


# ---------- Admin: customer management (origin/main) ----------

@admin_router.get("")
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

    users = db.scalars(
        stmt.offset(offset).limit(limit)
    ).unique().all()

    return {
        "items": [user_payload(user) for user in users],
        "offset": offset,
        "limit": limit,
    }


@admin_router.get("/{user_id}")
def get_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return user_payload(user)


@admin_router.patch("/{user_id}")
def admin_update_user(
    user_id: str,
    body: AdminUserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    data = body.model_dump(exclude_unset=True)

    if user.id == admin.id and data.get("is_active") is False:
        raise HTTPException(
            status_code=400,
            detail="Admin cannot deactivate their own account",
        )

    for field, value in data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return user_payload(user)


@admin_router.post("/{user_id}/deactivate")
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="Admin cannot deactivate their own account",
        )

    user.is_active = False
    db.commit()

    return {"message": "User deactivated", "user_id": user.id}


@admin_router.post("/{user_id}/activate")
def activate_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = True
    db.commit()

    return {"message": "User activated", "user_id": user.id}


# ---------- Initial admin setup (origin/main) ----------
#
# LƯU Ý (sau khi rà soát): lifespan KHÔNG GỌI HÀM NÀY nữa
# (xem app/main.py) để KHÔNG tự động cấp quyền Admin khi khởi động.
# Việc cấp phát Admin nội bộ dùng scripts/provision_admin.py.
# Hàm được giữ lại để không xóa code của origin/main; nếu chủ động gọi,
# phải có role admin trong DB (không được tạo role ngầm).

def bootstrap_admin(db: Session) -> None:
    """Create the first admin if credentials are configured."""
    import os

    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")

    if not email or not password:
        return

    existing = db.scalar(
        select(User).where(User.email == email)
    )
    if existing:
        return

    # Không tạo role "admin" ngầm nữa: phải có sẵn trong DB mới cấp phát
    admin_role = db.scalar(
        select(Role).where(Role.code == "admin")
    )
    if admin_role is None:
        raise RuntimeError(
            "BOOTSTRAP_ADMIN_EMAIL được cấu hình nhưng role 'admin' "
            "không tồn tại trong PostgreSQL. Không tự tạo role. "
            "Hãy seed RBAC hoặc dùng scripts/provision_admin.py."
        )

    admin_user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=os.getenv(
            "BOOTSTRAP_ADMIN_NAME", "Wildnote Admin"
        ),
        is_active=True,
        is_verified=True,
    )
    db.add(admin_user)
    db.flush()

    db.add(
        UserRole(
            user_id=admin_user.id,
            role_id=admin_role.id,
        )
    )
    db.commit()
