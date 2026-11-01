"""Environment configuration for the chatbot service."""
from __future__ import annotations

import os
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = next(
    (
        parent
        for parent in SERVICE_DIR.parents
        if (parent / "backend_services" / "service_auth").is_dir()
    ),
    None,
)


def _load_env(path: Path, *, allowed_keys: set[str] | None = None) -> None:
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if allowed_keys is not None and key not in allowed_keys:
            continue
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env(SERVICE_DIR / ".env")
# Reuse local auth database/JWT settings when running all services from the repo.
if REPO_ROOT is not None:
    _load_env(
        REPO_ROOT / "backend_services" / "service_auth" / ".env",
        allowed_keys={"DATABASE_URL", "JWT_SECRET_KEY", "JWT_ALGORITHM"},
    )

DATABASE_URL = os.getenv("DATABASE_URL", "")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "xiaomi/mimo-v2.6-flash").strip()
OPENROUTER_MAX_TOKENS = int(os.getenv("OPENROUTER_MAX_TOKENS", "800"))
OPENROUTER_TIMEOUT_SECONDS = float(os.getenv("OPENROUTER_TIMEOUT_SECONDS", "30"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]


def psycopg_dsn() -> str:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured for the chatbot service")
    if DATABASE_URL.startswith("postgresql+psycopg://"):
        return DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        return DATABASE_URL
    raise RuntimeError("Chatbot DATABASE_URL must use PostgreSQL")
