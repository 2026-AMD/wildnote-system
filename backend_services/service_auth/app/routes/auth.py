# Microservice Module: routes/auth.py
# API xác thực: đăng nhập, thông tin người dùng, tham chiếu RBAC.

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import (
    CurrentUser,
    get_current_user,
    require_permission,
)
from app.core.rate_limit import login_rate_limiter
from app.core.security import create_access_token, verify_password
from app.database import get_db
from app.db import repo


router = APIRouter(prefix="/auth", tags=["Authentication"])

# Các vai trò Admin nội bộ do quản trị viên cấp phát thủ công.
# super_admin KHÔNG nằm trong danh sách: không được tự cấp qua script Admin.
ADMIN_ROLE_CODES = frozenset({
    "science_moderator",
    "community_manager",
})


# Dữ liệu Frontend gửi khi đăng nhập
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


# Dữ liệu Backend trả về khi đăng nhập thành công
class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    display_name: str
    roles: list[str]


# Thông tin người dùng trả về bởi GET /auth/me
class MeResponse(BaseModel):
    user_id: UUID
    email: str
    display_name: str
    roles: list[str]
    permissions: list[str]


def _rate_limit_key(email: str, request: Request) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{email}|{client_host}"


@router.post("/login", response_model=LoginResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    # 1. Chuẩn hóa email
    email = data.email.strip().lower()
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

    # 9. Trả kết quả cho Frontend (không kèm mật khẩu/hash/secret)
    return LoginResponse(
        access_token=token,
        user_id=user.id,
        display_name=user.display_name,
        roles=roles,
    )


@router.get("/me", response_model=MeResponse)
def read_me(
    user: CurrentUser = Depends(get_current_user),
):
    """Trả về thông tin người dùng hiện tại và quyền thật từ database."""
    return MeResponse(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        roles=sorted(user.roles),
        permissions=sorted(user.permissions),
    )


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
