# Microservice Module: security.py
"""Password hashing, JWT access tokens and opaque token/OTP helpers."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash

from app import config

# Password hashing using Argon2
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plain-text password before saving it to the database."""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
    """Check a password against its stored hash."""
    if not hashed_password:
        return False
    try:
        return password_hash.verify(password, hashed_password)
    except Exception:
        return False


# ---------- JWT access tokens ----------


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT for a user."""
    now = datetime.now(timezone.utc)
    expires_at = now + (
        expires_delta
        or timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    payload = {
        "sub": subject,
        "iat": now,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        config.JWT_SECRET_KEY,
        algorithm=config.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict | None:
    """Validate a JWT and return its payload, or None if invalid."""
    try:
        return jwt.decode(
            token,
            config.JWT_SECRET_KEY,
            algorithms=[config.JWT_ALGORITHM],
        )
    except JWTError:
        return None


def access_token_ttl_seconds() -> int:
    return config.ACCESS_TOKEN_EXPIRE_MINUTES * 60


# ---------- Opaque tokens (refresh / password-reset) ----------


def generate_opaque_token() -> str:
    """Random URL-safe secret handed to the client exactly once."""
    return secrets.token_urlsafe(42)


def hash_opaque_token(token: str) -> str:
    """SHA-256 digest stored in the database; the raw token is never saved."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------- OTP codes ----------


def generate_otp(length: int | None = None) -> str:
    digits = length or config.OTP_LENGTH
    return "".join(secrets.choice("0123456789") for _ in range(digits))


def hash_otp(email: str, purpose: str, code: str) -> str:
    """OTP digest bound to (email, purpose) so hashes are not cross-usable."""
    material = f"{email.lower().strip()}:{purpose}:{code}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
