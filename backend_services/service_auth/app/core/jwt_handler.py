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
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app import config
from app.core.errors import ERROR_FORBIDDEN, ERROR_UNAUTHORIZED, ApiError
from app.db.database import get_db
from app.db.models_user import User

# Keep in sync with the RBAC seed (infrastructure/postgres/sql/03) and the
# frontend role enum (frontend_app/src/types/auth.ts).
ROLE_SUPER_ADMIN = "super_admin"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------- JWT access tokens ----------


def create_access_token(
    subject: str,
    session_version: int = 0,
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
        "ver": session_version,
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


# ---------- Middleware: token verification ----------


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)

    if not payload or not payload.get("sub"):
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "Invalid or expired access token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = db.get(User, payload["sub"])

    token_version = payload.get("ver", 0)
    if (
        user is None
        or not user.is_active
        or not isinstance(token_version, int)
        or token_version != user.session_version
    ):
        raise ApiError(
            ERROR_UNAUTHORIZED,
            "User not found or inactive",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not any(role.code == ROLE_SUPER_ADMIN for role in current_user.roles):
        raise ApiError(
            ERROR_FORBIDDEN,
            "Super admin permission required",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return current_user
