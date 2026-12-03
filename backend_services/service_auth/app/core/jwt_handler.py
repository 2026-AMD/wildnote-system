# Microservice Module: jwt_handler.py
"""JWT tokens and token verification (mind-map: core/jwt_handler.py).

- Login flow: ``create_access_token`` mints the access JWT for the user
  (subject = user id; admin permission is resolved from the DB role table
  via ``require_admin``).
- "Middleware Token Verified": ``get_current_user`` decodes the
  ``Authorization: Bearer <token>`` header, checks expiry and the user
  state, then lets the request through or answers 401 ``{code, message}``.
  FastAPI wires it as a per-route dependency — the framework's equivalent
  of HTTP middleware.
- Other services (community, biodiversity, ...) accept the same token by
  reusing this module together with the shared ``JWT_SECRET_KEY``.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone
# Nạp thành phần cần dùng: Annotated.
from typing import Annotated

# Nạp thành phần cần dùng: Depends, status.
from fastapi import Depends, status
# Nạp thành phần cần dùng: OAuth2PasswordBearer.
from fastapi.security import OAuth2PasswordBearer
# Nạp thành phần cần dùng: JWTError, jwt.
from jose import JWTError, jwt
# Nạp thành phần cần dùng: Session.
from sqlalchemy.orm import Session

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: ERROR_FORBIDDEN, ERROR_UNAUTHORIZED, ApiError.
from app.core.errors import ERROR_FORBIDDEN, ERROR_UNAUTHORIZED, ApiError
# Nạp thành phần cần dùng: get_db.
from app.db.database import get_db
# Nạp thành phần cần dùng: User.
from app.db.models_user import User

# Keep in sync with the RBAC seed (infrastructure/postgres/sql/03) and the
# frontend role enum (frontend_app/src/types/auth.ts).
ROLE_SUPER_ADMIN = "super_admin"

# Gán giá trị cho oauth2_scheme.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------- JWT access tokens ----------


# Định nghĩa hàm create_access_token và các bước xử lý của hàm.
def create_access_token(
    subject: str,
    session_version: int = 0,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT for a user."""
    # Gán giá trị cho now.
    now = datetime.now(timezone.utc)
    # Gán giá trị cho expires_at.
    expires_at = now + (
        expires_delta
        or timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    # Gán giá trị cho payload.
    payload = {
        "sub": subject,
        "ver": session_version,
        "iat": now,
        "exp": expires_at,
    }

    # Trả kết quả cho nơi gọi hàm.
    return jwt.encode(
        payload,
        config.JWT_SECRET_KEY,
        algorithm=config.JWT_ALGORITHM,
    )


# Định nghĩa hàm decode_access_token và các bước xử lý của hàm.
def decode_access_token(token: str) -> dict | None:
    """Validate a JWT and return its payload, or None if invalid."""
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return jwt.decode(
            token,
            config.JWT_SECRET_KEY,
            algorithms=[config.JWT_ALGORITHM],
        )
    except JWTError:
        # Trả kết quả cho nơi gọi hàm.
        return None


# Định nghĩa hàm access_token_ttl_seconds và các bước xử lý của hàm.
def access_token_ttl_seconds() -> int:
    # Trả kết quả cho nơi gọi hàm.
    return config.ACCESS_TOKEN_EXPIRE_MINUTES * 60


# ---------- Middleware: token verification ----------


# Định nghĩa hàm get_current_user và các bước xử lý của hàm.
def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    # Gán giá trị cho payload.
    payload = decode_access_token(token)

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not payload or not payload.get("sub"):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "Invalid or expired access token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Gán giá trị cho user.
    user = db.get(User, payload["sub"])

    # Gán giá trị cho token_version.
    token_version = payload.get("ver", 0)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (
        user is None
        or not user.is_active
        or isinstance(token_version, bool)
        or not isinstance(token_version, int)
        or token_version != user.session_version
    ):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "User not found or inactive",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Trả kết quả cho nơi gọi hàm.
    return user


# Định nghĩa hàm require_admin và các bước xử lý của hàm.
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not any(role.code == ROLE_SUPER_ADMIN for role in current_user.roles):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_FORBIDDEN,
            "Super admin permission required",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    # Trả kết quả cho nơi gọi hàm.
    return current_user
