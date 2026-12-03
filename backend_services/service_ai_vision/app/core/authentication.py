"""Shared JWT-backed principal and role dependencies for local DB services."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: Path.
from pathlib import Path
# Nạp thành phần cần dùng: Any, Callable.
from typing import Any, Callable

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: Depends, HTTPException, status.
from fastapi import Depends, HTTPException, status
# Nạp thành phần cần dùng: HTTPAuthorizationCredentials, HTTPBearer.
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
# Nạp thành phần cần dùng: JWTError, jwt.
from jose import JWTError, jwt

# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn


# Định nghĩa hàm _auth_setting và các bước xử lý của hàm.
def _auth_setting(name: str, default: str = "") -> str:
    # Gán giá trị cho value.
    value = os.getenv(name, "").strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if value:
        # Trả kết quả cho nơi gọi hàm.
        return value
    # Gán giá trị cho source.
    source = next(
        (parent / "backend_services" / "service_auth" / ".env"
         for parent in Path(__file__).resolve().parents
         if (parent / "backend_services" / "service_auth" / ".env").is_file()),
        None,
    )
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if source is not None:
        # Duyệt lần lượt các phần tử qua raw.
        for raw in source.read_text(encoding="utf-8").splitlines():
            # Gán giá trị cho line.
            line = raw.strip()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if line and not line.startswith("#") and "=" in line:
                # Gán giá trị cho (key, _, raw_value).
                key, _, raw_value = line.partition("=")
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if key.strip() == name:
                    # Trả kết quả cho nơi gọi hàm.
                    return raw_value.strip().strip('"').strip("'")
    # Trả kết quả cho nơi gọi hàm.
    return default


# Gán giá trị cho JWT_SECRET_KEY.
JWT_SECRET_KEY = _auth_setting("JWT_SECRET_KEY")
# Gán giá trị cho JWT_ALGORITHM.
JWT_ALGORITHM = _auth_setting("JWT_ALGORITHM", "HS256")
# Gán giá trị cho bearer.
bearer = HTTPBearer(auto_error=False)


# Định nghĩa hàm current_principal và các bước xử lý của hàm.
def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict[str, Any]:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if credentials is None or credentials.scheme.lower() != "bearer":
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not JWT_SECRET_KEY:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="JWT verification is not configured")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho claims.
        claims = jwt.decode(credentials.credentials, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        # Gán giá trị cho user_id.
        user_id = str(claims["sub"])
        token_version = claims.get("ver", 0)
        if isinstance(token_version, bool) or not isinstance(token_version, int):
            raise ValueError("Invalid token version")
    except (JWTError, KeyError, TypeError, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with psycopg.connect(get_dsn(), connect_timeout=8) as conn:
            # Mở tài nguyên trong phạm vi được quản lý tự động.
            with conn.cursor() as cur:
                # Gọi cur.execute để thực hiện bước xử lý.
                cur.execute(
                    """
                    SELECT u.id, u.email, u.is_active, u.session_version,
                           COALESCE(array_agg(DISTINCT r.code) FILTER (WHERE r.code IS NOT NULL), ARRAY[]::text[]),
                           COALESCE(array_agg(DISTINCT p.code) FILTER (WHERE p.code IS NOT NULL), ARRAY[]::text[])
                    FROM auth.users u
                    LEFT JOIN auth.user_roles ur ON ur.user_id = u.id
                    LEFT JOIN auth.roles r ON r.id = ur.role_id
                    LEFT JOIN auth.role_permissions rp ON rp.role_id = r.id
                    LEFT JOIN auth.permissions p ON p.id = rp.permission_id
                    WHERE u.id = %s
                    GROUP BY u.id, u.email, u.is_active, u.session_version
                    """,
                    (user_id,),
                )
                # Gán giá trị cho row.
                row = cur.fetchone()
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Account status is unavailable") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if row is None or not row[2] or row[3] != token_version:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is not active")
    # Trả kết quả cho nơi gọi hàm.
    return {
        "id": str(row[0]),
        "email": row[1],
        "roles": list(row[4] or []),
        "permissions": list(row[5] or []),
    }


# Định nghĩa hàm require_roles và các bước xử lý của hàm.
def require_roles(*allowed_roles: str) -> Callable[..., dict[str, Any]]:
    # Định nghĩa hàm dependency và các bước xử lý của hàm.
    def dependency(principal: dict[str, Any] = Depends(current_principal)) -> dict[str, Any]:
        # Gán giá trị cho roles.
        roles = set(principal["roles"])
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if "super_admin" in roles or roles.intersection(allowed_roles):
            # Trả kết quả cho nơi gọi hàm.
            return principal
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    # Trả kết quả cho nơi gọi hàm.
    return dependency


# Định nghĩa hàm require_permissions và các bước xử lý của hàm.
def require_permissions(*allowed_permissions: str) -> Callable[..., dict[str, Any]]:
    # Định nghĩa hàm dependency và các bước xử lý của hàm.
    def dependency(principal: dict[str, Any] = Depends(current_principal)) -> dict[str, Any]:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if "super_admin" in principal["roles"]:
            # Trả kết quả cho nơi gọi hàm.
            return principal
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if set(principal["permissions"]).intersection(allowed_permissions):
            # Trả kết quả cho nơi gọi hàm.
            return principal
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
    # Trả kết quả cho nơi gọi hàm.
    return dependency