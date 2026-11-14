# Microservice Module: config.py
"""Centralized environment configuration for the auth service.

Reads a local ``.env`` file (if present) without overriding variables that
are already set in the process environment. Import this module BEFORE
``app.db.database`` so ``DATABASE_URL`` is available when the engine is
created.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: secrets.
import secrets
# Nạp thành phần cần dùng: Path.
from pathlib import Path


# Định nghĩa hàm _load_dotenv và các bước xử lý của hàm.
def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (no extra dependency)."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not path.is_file():
        # Trả kết quả cho nơi gọi hàm.
        return
    # Duyệt lần lượt các phần tử qua raw_line.
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        # Gán giá trị cho line.
        line = raw_line.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not line or line.startswith("#") or "=" not in line:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho (key, _, value).
        key, _, value = line.partition("=")
        # Gán giá trị cho key.
        key = key.strip()
        # Gán giá trị cho value.
        value = value.strip().strip('"').strip("'")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key and key not in os.environ:
            # Gán giá trị cho os.environ[key].
            os.environ[key] = value


# Gán giá trị cho _SERVICE_ROOT.
_SERVICE_ROOT = Path(__file__).resolve().parents[1]
# Gọi _load_dotenv để thực hiện bước xử lý.
_load_dotenv(_SERVICE_ROOT / ".env")


# Định nghĩa hàm _int và các bước xử lý của hàm.
def _int(name: str, default: int) -> int:
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return int(os.getenv(name, str(default)))
    except ValueError:
        # Trả kết quả cho nơi gọi hàm.
        return default


# Định nghĩa hàm _bool và các bước xử lý của hàm.
def _bool(name: str, default: bool) -> bool:
    # Gán giá trị cho raw.
    raw = os.getenv(name)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if raw is None:
        # Trả kết quả cho nơi gọi hàm.
        return default
    # Trả kết quả cho nơi gọi hàm.
    return raw.strip().lower() not in {"0", "false", "no", "off"}


# ---------- Database / schema ----------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./wildnote_auth.db")

# PostgreSQL schema that owns the auth tables ("" disables schema
# qualification, e.g. for SQLite-based tests where tables live in main).
DB_SCHEMA_AUTH = os.getenv("DB_SCHEMA_AUTH", "auth") or None

# SQLite has no schemas — drop qualification automatically so the legacy
# local-dev fallback (and the test-suite) keeps working.
if DATABASE_URL.startswith("sqlite"):
    # Gán giá trị cho DB_SCHEMA_AUTH.
    DB_SCHEMA_AUTH = None

# ---------- JWT ----------
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
# Gán giá trị cho JWT_SECRET_KEY.
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")

# ---------- Token / OTP lifetimes ----------
ACCESS_TOKEN_EXPIRE_MINUTES = _int("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
# Gán giá trị cho REFRESH_TOKEN_TTL_DAYS.
REFRESH_TOKEN_TTL_DAYS = _int("REFRESH_TOKEN_TTL_DAYS", 14)
# Gán giá trị cho RESET_TOKEN_TTL_MINUTES.
RESET_TOKEN_TTL_MINUTES = _int("RESET_TOKEN_TTL_MINUTES", 15)

# Gán giá trị cho OTP_LENGTH.
OTP_LENGTH = _int("OTP_LENGTH", 6)
# Gán giá trị cho OTP_TTL_MINUTES.
OTP_TTL_MINUTES = _int("OTP_TTL_MINUTES", 5)
# Gán giá trị cho OTP_MAX_ATTEMPTS.
OTP_MAX_ATTEMPTS = _int("OTP_MAX_ATTEMPTS", 3)
# Gán giá trị cho RESEND_COOLDOWN_SECONDS.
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
# Gán giá trị cho SMTP_PORT.
SMTP_PORT = _int("SMTP_PORT", 587)
# Gán giá trị cho SMTP_USER.
SMTP_USER = os.getenv("SMTP_USER", "")
# Gán giá trị cho SMTP_PASSWORD.
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
# Gán giá trị cho SMTP_FROM.
SMTP_FROM = os.getenv("SMTP_FROM", "")
# Gán giá trị cho SMTP_STARTTLS.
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
# Gán giá trị cho OAUTH_REDIRECT_URIS.
OAUTH_REDIRECT_URIS = [
    uri.strip() for uri in os.getenv(
        "OAUTH_REDIRECT_URIS", "http://localhost:8081/oauth/callback,wildnote://oauth/callback"
    ).split(",") if uri.strip()
]
# Gán giá trị cho GOOGLE_CLIENT_ID.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
# Gán giá trị cho GOOGLE_CLIENT_SECRET.
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
# Gán giá trị cho FACEBOOK_APP_ID.
FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID", "").strip()
# Gán giá trị cho FACEBOOK_APP_SECRET.
FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "").strip()
# Set the supported version shown in your Meta app dashboard.
FACEBOOK_GRAPH_VERSION = os.getenv("FACEBOOK_GRAPH_VERSION", "").strip()

# ---------- Bootstrap admin ----------
BOOTSTRAP_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
# Gán giá trị cho BOOTSTRAP_ADMIN_USERNAME.
BOOTSTRAP_ADMIN_USERNAME = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin").strip().lower()
# Gán giá trị cho BOOTSTRAP_ADMIN_PASSWORD.
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
# Gán giá trị cho BOOTSTRAP_ADMIN_NAME.
BOOTSTRAP_ADMIN_NAME = os.getenv("BOOTSTRAP_ADMIN_NAME", "Wildnote Admin")

# ---------- Resolved secrets ----------
if not JWT_SECRET_KEY:
    # Ephemeral secret so the service still boots for local testing.
    # Tokens die on restart — set JWT_SECRET_KEY for any shared environment.
    JWT_SECRET_KEY = secrets.token_urlsafe(48)
