# Microservice Module: security.py
"""Password hashing and opaque token helpers.

Mind-map: Register/Login → "mật khẩu hash qua security.py". JWT handling
lives in ``core/jwt_handler.py``; OTP codes in ``core/otp_generation.py``.
"""
from __future__ import annotations

import hashlib
import secrets

from pwdlib import PasswordHash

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


# ---------- Opaque tokens (refresh / password-reset) ----------


def generate_opaque_token() -> str:
    """Random URL-safe secret handed to the client exactly once."""
    return secrets.token_urlsafe(42)


def hash_opaque_token(token: str) -> str:
    """SHA-256 digest stored in the database; the raw token is never saved."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
