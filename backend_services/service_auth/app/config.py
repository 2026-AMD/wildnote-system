# Microservice Module: config.py
"""Centralized environment configuration for the auth service.

Reads a local ``.env`` file (if present) without overriding variables that
are already set in the process environment. Import this module BEFORE
``app.db.database`` so ``DATABASE_URL`` is available when the engine is
created.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (no extra dependency)."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_SERVICE_ROOT = Path(__file__).resolve().parents[1]
_load_dotenv(_SERVICE_ROOT / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


# ---------- Database / schema ----------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./wildnote_auth.db")

# PostgreSQL schema that owns the auth tables ("" disables schema
# qualification, e.g. for SQLite-based tests where tables live in main).
DB_SCHEMA_AUTH = os.getenv("DB_SCHEMA_AUTH", "auth") or None

# SQLite has no schemas — drop qualification automatically so the legacy
# local-dev fallback (and the test-suite) keeps working.
if DATABASE_URL.startswith("sqlite"):
    DB_SCHEMA_AUTH = None

# ---------- JWT ----------
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")

# ---------- Token / OTP lifetimes ----------
ACCESS_TOKEN_EXPIRE_MINUTES = _int("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
REFRESH_TOKEN_TTL_DAYS = _int("REFRESH_TOKEN_TTL_DAYS", 14)
RESET_TOKEN_TTL_MINUTES = _int("RESET_TOKEN_TTL_MINUTES", 15)

OTP_LENGTH = _int("OTP_LENGTH", 6)
OTP_TTL_MINUTES = _int("OTP_TTL_MINUTES", 5)
OTP_MAX_ATTEMPTS = _int("OTP_MAX_ATTEMPTS", 3)
RESEND_COOLDOWN_SECONDS = _int("RESEND_COOLDOWN_SECONDS", 60)

# ---------- Behaviour switches ----------
# Console OTP delivery is opt-in; real email is the default for non-test runs.
AUTH_DEV_MODE = _bool("AUTH_DEV_MODE", False)

# A freshly registered account must wait this many days before it may call
# /auth/logout (business rule: avoids burning sign-in/sign-out token churn
# on throwaway accounts). 0 disables the restriction.
AUTH_SIGNOUT_COOLDOWN_DAYS = _int("AUTH_SIGNOUT_COOLDOWN_DAYS", 7)

# ---------- SMTP (used when AUTH_DEV_MODE=0) ----------
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = _int("SMTP_PORT", 587)
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "")
SMTP_STARTTLS = _bool("SMTP_STARTTLS", True)

# ---------- CORS ----------
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

# ---------- Social sign-in ----------
# OAuth callbacks use the public Gateway URL, never a client-supplied Host.
OAUTH_PUBLIC_URL = os.getenv("OAUTH_PUBLIC_URL", "http://localhost:8000").rstrip("/")
OAUTH_REDIRECT_URIS = [
    uri.strip() for uri in os.getenv(
        "OAUTH_REDIRECT_URIS", "http://localhost:8081/oauth/callback,wildnote://oauth/callback"
    ).split(",") if uri.strip()
]
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID", "").strip()
FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "").strip()
# Set the supported version shown in your Meta app dashboard.
FACEBOOK_GRAPH_VERSION = os.getenv("FACEBOOK_GRAPH_VERSION", "").strip()

# ---------- Bootstrap admin ----------
BOOTSTRAP_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
BOOTSTRAP_ADMIN_USERNAME = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin").strip().lower()
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
BOOTSTRAP_ADMIN_NAME = os.getenv("BOOTSTRAP_ADMIN_NAME", "Wildnote Admin")

# ---------- Resolved secrets ----------
if not JWT_SECRET_KEY:
    # Ephemeral secret so the service still boots for local testing.
    # Tokens die on restart — set JWT_SECRET_KEY for any shared environment.
    JWT_SECRET_KEY = secrets.token_urlsafe(48)
