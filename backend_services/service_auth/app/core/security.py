# Microservice Module: security.py
# Kết hợp giữa feature/auth-service và origin/main:
# - feature/auth-service: PyJWT, secret qua pydantic-settings (.env),
#   claims iss/aud/type/jti, TokenError tường minh.
# - origin/main: cấu hình JWT qua environment variable,
#   verify_password không ném exception khi hash hỏng.

import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT
from pwdlib import PasswordHash

from app.database import settings


# Password hashing using Argon2
password_hash = PasswordHash.recommended()

# JWT configuration
# Secret lấy từ settings (env vars > file .env) — validate bắt buộc khi khởi động.
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

# Issuer / Audience phải khớp với payload do create_access_token() tạo
JWT_ISSUER = "wildnote-auth"
JWT_AUDIENCE = "wildnote-api"
TOKEN_TYPE_ACCESS = "access"


class TokenError(Exception):
    """Chữ ký hoặc Claims của JWT không hợp lệ."""


def hash_password(password: str) -> str:
    """Hash a plain-text password before saving it to the database."""
    return password_hash.hash(password)


def verify_password(
    password: str,
    hashed_password: str | None,
) -> bool:
    """Check a password against its stored hash.

    Trả False nếu chưa có hash hoặc hash lưu trữ bị hỏng (không ném lỗi).
    """
    if not hashed_password:
        return False
    try:
        return password_hash.verify(password, hashed_password)
    except Exception:
        return False


def create_access_token(
    user_id: uuid.UUID | str,
    expires_delta: timedelta | None = None,
) -> str:
    """Tạo JWT Access Token cho người dùng.

    - Chấp nhận UUID hoặc str (origin/main truyền subject dạng str).
    - expires_delta cho phép override thời hạn (origin/main).
    """
    now = datetime.now(timezone.utc)
    expires_at = now + (
        expires_delta
        or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    payload = {
        "sub": str(user_id),
        "type": TOKEN_TYPE_ACCESS,
        "iat": now,
        "exp": expires_at,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": str(uuid.uuid4()),
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=JWT_ALGORITHM,
    )

    return token


def decode_access_token(token: str) -> dict:
    """Giải mã và xác minh JWT Access Token.

    Kiểm tra: chữ ký, hạn dùng (exp), issuer, audience
    và loại token (type=access).

    Nâng TokenError nếu token không hợp lệ hoặc đã hết hạn
    (các route của origin/main cần bắt TokenError để trả 401).
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": ["exp", "iat", "sub", "iss", "aud", "type"]
            },
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Token không hợp lệ hoặc đã hết hạn") from exc

    if payload.get("type") != TOKEN_TYPE_ACCESS:
        raise TokenError("Loại token không được phép truy cập")

    return payload


def get_token_subject(payload: dict) -> uuid.UUID:
    """Lấy user_id (sub) từ payload đã xác minh."""
    try:
        return uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise TokenError("Payload thiếu subject hợp lệ") from exc
