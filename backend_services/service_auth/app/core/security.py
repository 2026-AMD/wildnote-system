
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.database import settings


# Hash mật khẩu bằng Argon2
password_hash = PasswordHash.recommended()

# Cấu hình JWT
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Issuer / Audience phải khớp với payload do create_access_token() tạo
JWT_ISSUER = "wildnote-auth"
JWT_AUDIENCE = "wildnote-api"
TOKEN_TYPE_ACCESS = "access"


class TokenError(Exception):
    """Chữ ký hoặc Claims của JWT không hợp lệ."""


def hash_password(password: str) -> str:
    """Hash mật khẩu trước khi lưu vào PostgreSQL."""
    return password_hash.hash(password)


def verify_password(
    password: str,
    hashed_password: str | None
) -> bool:
    """Kiểm tra mật khẩu khi đăng nhập."""
    if not hashed_password:
        return False

    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: uuid.UUID) -> str:
    """Tạo JWT Access Token cho người dùng."""
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "type": TOKEN_TYPE_ACCESS,
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": str(uuid.uuid4())
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=JWT_ALGORITHM
    )

    return token


def decode_access_token(token: str) -> dict:
    """Giải mã và xác minh JWT Access Token.

    Kiểm tra: chữ ký HS256, hạn dùng (exp), issuer, audience
    và loại token (type=access).

    Nâng TokenError nếu token không hợp lệ hoặc đã hết hạn.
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
