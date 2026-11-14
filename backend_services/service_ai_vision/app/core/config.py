# config.py — cau hinh DB va AI Vision cho service_ai_vision (dev local + Docker)
#
# Uu tien bien moi truong (Docker/compose). Neu thieu, fallback doc
# backend_services/service_auth/.env va backend_services/service_chatbot/.env.

# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Gán giá trị cho REPO_ROOT.
REPO_ROOT = next(
    (
        parent
        for parent in Path(__file__).resolve().parents
        if (parent / "backend_services" / "service_auth").is_dir()
    ),
    None,
)
# Gán giá trị cho AUTH_ENV.
AUTH_ENV = (
    REPO_ROOT / "backend_services" / "service_auth" / ".env"
    if REPO_ROOT is not None
    else None
)
# Gán giá trị cho CHATBOT_ENV.
CHATBOT_ENV = (
    REPO_ROOT / "backend_services" / "service_chatbot" / ".env"
    if REPO_ROOT is not None
    else None
)

# Gán giá trị cho _DB_KEYS.
_DB_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
# Gán giá trị cho _CONFIG_KEYS.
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


# Định nghĩa hàm _load_env_file và các bước xử lý của hàm.
def _load_env_file(env_path: Path | None) -> None:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if env_path is None or not env_path.exists():
        # Trả kết quả cho nơi gọi hàm.
        return
    # Duyệt lần lượt các phần tử qua line.
    for line in env_path.read_text(encoding="utf-8").splitlines():
        # Gán giá trị cho line.
        line = line.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if line and not line.startswith("#") and "=" in line:
            # Gán giá trị cho (k, v).
            k, v = line.split("=", 1)
            # Gán giá trị cho k.
            k = k.strip()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if k in _CONFIG_KEYS and not os.environ.get(k):
                # Gán giá trị cho os.environ[k].
                os.environ[k] = v.strip().strip('"').strip("'")


# Định nghĩa hàm _load_fallback_env và các bước xử lý của hàm.
def _load_fallback_env() -> None:
    # Gọi _load_env_file để thực hiện bước xử lý.
    _load_env_file(AUTH_ENV)
    # Gọi _load_env_file để thực hiện bước xử lý.
    _load_env_file(CHATBOT_ENV)


# Load service-local settings first, then DB/JWT/OpenRouter defaults from sibling .env files.
if AUTH_ENV is not None:
    # Gán giá trị cho service_env.
    service_env = Path(__file__).resolve().parents[2] / ".env"
    # Gọi _load_env_file để thực hiện bước xử lý.
    _load_env_file(service_env)
    # Gọi _load_fallback_env để thực hiện bước xử lý.
    _load_fallback_env()

# Gán giá trị cho JWT_SECRET_KEY.
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
# Gán giá trị cho JWT_ALGORITHM.
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
# Gán giá trị cho VISION_PROVIDER_URL.
VISION_PROVIDER_URL = os.getenv("VISION_PROVIDER_URL", "").strip()
# Gán giá trị cho VISION_PROVIDER_API_KEY.
VISION_PROVIDER_API_KEY = os.getenv("VISION_PROVIDER_API_KEY", "").strip()
# Gán giá trị cho VISION_PROVIDER_TIMEOUT_SECONDS.
VISION_PROVIDER_TIMEOUT_SECONDS = float(os.getenv("VISION_PROVIDER_TIMEOUT_SECONDS", "30"))
# Gán giá trị cho OPENROUTER_API_KEY.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
# Gán giá trị cho OPENROUTER_VISION_MODEL.
OPENROUTER_VISION_MODEL = os.getenv("OPENROUTER_VISION_MODEL", "openai/gpt-4o-mini").strip()


# Định nghĩa hàm get_dsn và các bước xử lý của hàm.
def get_dsn() -> str:
    """Ket noi den database Wildnote. Neu thieu bien -> raise loi cau hinh ro rang."""
    # Gán giá trị cho missing.
    missing = [k for k in _DB_KEYS if not os.environ.get(k)]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if missing:
        # Gọi _load_fallback_env để thực hiện bước xử lý.
        _load_fallback_env()
        # Gán giá trị cho missing.
        missing = [k for k in _DB_KEYS if not os.environ.get(k)]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if missing:
        # Báo lỗi để nơi gọi xử lý.
        raise RuntimeError(
            f"CAU HINH THIEU DB: {missing}. "
            "Dat bien moi truong hoac them vao backend_services/service_auth/.env"
        )
    # Trả kết quả cho nơi gọi hàm.
    return (
        f"host={os.environ['DB_HOST']} port={os.environ['DB_PORT']} "
        f"dbname={os.environ['DB_NAME']} user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']}"
    )
