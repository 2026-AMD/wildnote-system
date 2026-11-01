"""Shared JWT-backed principal and role dependencies for local DB services."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

import psycopg
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import get_dsn


def _auth_setting(name: str, default: str = "") -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value
    source = next(
        (parent / "backend_services" / "service_auth" / ".env"
         for parent in Path(__file__).resolve().parents
         if (parent / "backend_services" / "service_auth" / ".env").is_file()),
        None,
    )
    if source is not None:
        for raw in source.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, raw_value = line.partition("=")
                if key.strip() == name:
                    return raw_value.strip().strip('"').strip("'")
    return default


JWT_SECRET_KEY = _auth_setting("JWT_SECRET_KEY")
JWT_ALGORITHM = _auth_setting("JWT_ALGORITHM", "HS256")
bearer = HTTPBearer(auto_error=False)


def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if not JWT_SECRET_KEY:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="JWT verification is not configured")
    try:
        claims = jwt.decode(credentials.credentials, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = str(claims["sub"])
    except (JWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc
    try:
        with psycopg.connect(get_dsn(), connect_timeout=8) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT u.id, u.email, u.is_active,
                           COALESCE(array_agg(DISTINCT r.code) FILTER (WHERE r.code IS NOT NULL), ARRAY[]::text[]),
                           COALESCE(array_agg(DISTINCT p.code) FILTER (WHERE p.code IS NOT NULL), ARRAY[]::text[])
                    FROM auth.users u
                    LEFT JOIN auth.user_roles ur ON ur.user_id = u.id
                    LEFT JOIN auth.roles r ON r.id = ur.role_id
                    LEFT JOIN auth.role_permissions rp ON rp.role_id = r.id
                    LEFT JOIN auth.permissions p ON p.id = rp.permission_id
                    WHERE u.id = %s
                    GROUP BY u.id, u.email, u.is_active
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Account status is unavailable") from exc
    if row is None or not row[2]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is not active")
    return {
        "id": str(row[0]),
        "email": row[1],
        "roles": list(row[3] or []),
        "permissions": list(row[4] or []),
    }


def require_roles(*allowed_roles: str) -> Callable[..., dict[str, Any]]:
    def dependency(principal: dict[str, Any] = Depends(current_principal)) -> dict[str, Any]:
        roles = set(principal["roles"])
        if "super_admin" in roles or roles.intersection(allowed_roles):
            return principal
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return dependency


def require_permissions(*allowed_permissions: str) -> Callable[..., dict[str, Any]]:
    def dependency(principal: dict[str, Any] = Depends(current_principal)) -> dict[str, Any]:
        if "super_admin" in principal["roles"]:
            return principal
        if set(principal["permissions"]).intersection(allowed_permissions):
            return principal
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
    return dependency