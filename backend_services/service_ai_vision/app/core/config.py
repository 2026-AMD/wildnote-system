# config.py — cau hinh DB va AI Vision cho service_ai_vision (dev local + Docker)
#
# Uu tien bien moi truong (Docker/compose). Neu thieu, fallback doc
# backend_services/service_auth/.env va backend_services/service_chatbot/.env.

import os
from pathlib import Path

REPO_ROOT = next(
    (
        parent
        for parent in Path(__file__).resolve().parents
        if (parent / "backend_services" / "service_auth").is_dir()
    ),
    None,
)
AUTH_ENV = (
    REPO_ROOT / "backend_services" / "service_auth" / ".env"
    if REPO_ROOT is not None
    else None
)
CHATBOT_ENV = (
    REPO_ROOT / "backend_services" / "service_chatbot" / ".env"
    if REPO_ROOT is not None
    else None
)

_DB_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
_CONFIG_KEYS = set(_DB_KEYS) | {
    "JWT_SECRET_KEY",
    "JWT_ALGORITHM",
    "VISION_PROVIDER_URL",
    "VISION_PROVIDER_API_KEY",
    "VISION_PROVIDER_TIMEOUT_SECONDS",
    "OPENROUTER_API_KEY",
    "OPENROUTER_VISION_MODEL",
    "CORS_ORIGINS",
}


def _load_env_file(env_path: Path | None) -> None:
    if env_path is None or not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            if k in _CONFIG_KEYS and not os.environ.get(k):
                os.environ[k] = v.strip().strip('"').strip("'")


def _load_fallback_env() -> None:
    _load_env_file(AUTH_ENV)
    _load_env_file(CHATBOT_ENV)


# Load service-local settings first, then DB/JWT/OpenRouter defaults from sibling .env files.
if AUTH_ENV is not None:
    service_env = Path(__file__).resolve().parents[2] / ".env"
    _load_env_file(service_env)
    _load_fallback_env()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
VISION_PROVIDER_URL = os.getenv("VISION_PROVIDER_URL", "").strip()
VISION_PROVIDER_API_KEY = os.getenv("VISION_PROVIDER_API_KEY", "").strip()
VISION_PROVIDER_TIMEOUT_SECONDS = float(os.getenv("VISION_PROVIDER_TIMEOUT_SECONDS", "30"))
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_VISION_MODEL = os.getenv("OPENROUTER_VISION_MODEL", "openai/gpt-4o-mini").strip()


def get_dsn() -> str:
    """Ket noi den database Wildnote. Neu thieu bien -> raise loi cau hinh ro rang."""
    missing = [k for k in _DB_KEYS if not os.environ.get(k)]
    if missing:
        _load_fallback_env()
        missing = [k for k in _DB_KEYS if not os.environ.get(k)]
    if missing:
        raise RuntimeError(
            f"CAU HINH THIEU DB: {missing}. "
            "Dat bien moi truong hoac them vao backend_services/service_auth/.env"
        )
    return (
        f"host={os.environ['DB_HOST']} port={os.environ['DB_PORT']} "
        f"dbname={os.environ['DB_NAME']} user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']}"
    )
