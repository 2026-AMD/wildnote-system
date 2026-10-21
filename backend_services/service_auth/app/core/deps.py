# Microservice Module: deps.py
# FastAPI dependencies tái sử dụng cho xác thực JWT và phân quyền RBAC.
#
# Nguyên tắc bảo mật:
# - JWT chỉ xác minh danh tính (sub). Role và permission LUÔN được đọc
#   từ PostgreSQL theo từng request, không tin vào claims cũ trong token.
# - Mặc định từ chối: thiếu token -> 401, token sai -> 401, thiếu quyền -> 403.

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import (
    TokenError,
    decode_access_token,
    get_token_subject,
)
from app.database import get_db
from app.db import repo

# Trích Authorization: Bearer <token>.
# auto_error=False để tự kiểm soát thông báo lỗi (401 rõ ràng).
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False,
)


@dataclass(frozen=True)
class CurrentUser:
    """Thông tin người dùng đã xác thực, kèm role/permission từ database."""
    id: UUID
    email: str
    display_name: str
    roles: frozenset[str]
    permissions: frozenset[str]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """Xác thực JWT và trả về người dùng kèm quyền thật từ database.

    - Không có token: 401.
    - Token sai chữ ký / hết hạn / sai iss, aud, type: 401.
    - User không tồn tại hoặc đã bị vô hiệu hóa: 401 (phiên không còn giá trị).
    """
    if not token:
        raise _unauthorized("Chưa đăng nhập: thiếu access token")

    try:
        payload = decode_access_token(token)
        user_id = get_token_subject(payload)
    except TokenError as exc:
        raise _unauthorized(str(exc)) from exc

    user = repo.get_user_by_id(db, user_id)
    if user is None:
        raise _unauthorized("Người dùng không tồn tại")

    if not user.is_active:
        raise _unauthorized("Tài khoản đã bị vô hiệu hóa")

    roles = frozenset(repo.get_user_roles(db, user.id))
    permissions = frozenset(repo.get_user_permissions(db, user.id))

    return CurrentUser(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        roles=roles,
        permissions=permissions,
    )


def require_permission(permission_code: str):
    """Dependency yêu cầu user có đúng permission_code trong database.

    Ví dụ:
        @router.get("/...")
        def handler(user = Depends(require_permission("community.posts.moderate"))):
            ...

    science_moderator và community_manager không có quyền của nhau
    vì permission đến từ auth.role_permissions trong PostgreSQL.
    """

    async def checker(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if permission_code not in user.permissions:
            raise _forbidden(
                f"Bạn không có quyền {permission_code}"
            )
        return user

    return checker


def require_role(*role_codes: str):
    """Dependency yêu cầu user sở hữu ít nhất một trong các role.

    Ví dụ:
        def handler(user = Depends(require_role("science_moderator"))):
            ...
    """

    async def checker(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if not set(role_codes).intersection(user.roles):
            allowed = ", ".join(role_codes)
            raise _forbidden(f"Yêu cầu một trong các vai trò: {allowed}")
        return user

    return checker


async def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Yêu cầu user có ít nhất một vai trò Admin nội bộ.

    Lưu ý: nên dùng require_permission() cho endpoint nghiệp vụ cụ thể;
    dependency này chỉ chặn người dùng thường.
    """
    admin_roles = {"science_moderator", "community_manager"}
    if not admin_roles.intersection(user.roles):
        raise _forbidden("Chỉ Admin mới được truy cập")
    return user
