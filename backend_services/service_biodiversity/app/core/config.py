# config.py — cau hinh DB chung cho service_biodiversity (dev local + Docker)
#
# Uu tien bien moi truong (Docker/compose). Neu thieu, fallback doc
# backend_services/service_auth/.env (noi dang chua DB_* cua moi truong dev).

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

_DB_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


def _load_fallback_env() -> None:
    if AUTH_ENV is None or not AUTH_ENV.exists():
        return
    for line in AUTH_ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            if k in _DB_KEYS and not os.environ.get(k):
                os.environ[k] = v.strip().strip('"').strip("'")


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
