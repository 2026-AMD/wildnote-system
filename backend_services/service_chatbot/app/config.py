"""Environment configuration for the chatbot service."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Gán giá trị cho SERVICE_DIR.
SERVICE_DIR = Path(__file__).resolve().parents[1]
# Gán giá trị cho REPO_ROOT.
REPO_ROOT = next(
    (
        parent
        for parent in SERVICE_DIR.parents
        if (parent / "backend_services" / "service_auth").is_dir()
    ),
    None,
)


# Định nghĩa hàm _load_env và các bước xử lý của hàm.
def _load_env(path: Path, *, allowed_keys: set[str] | None = None) -> None:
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
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if allowed_keys is not None and key not in allowed_keys:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gán giá trị cho value.
        value = value.strip().strip('"').strip("'")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if key and key not in os.environ:
            # Gán giá trị cho os.environ[key].
            os.environ[key] = value


# Gọi _load_env để thực hiện bước xử lý.
_load_env(SERVICE_DIR / ".env")
# Reuse local auth database/JWT settings when running all services from the repo.
if REPO_ROOT is not None:
    # Gọi _load_env để thực hiện bước xử lý.
    _load_env(
        REPO_ROOT / "backend_services" / "service_auth" / ".env",
        allowed_keys={"DATABASE_URL", "JWT_SECRET_KEY", "JWT_ALGORITHM"},
    )

# Gán giá trị cho DATABASE_URL.
DATABASE_URL = os.getenv("DATABASE_URL", "")
# Gán giá trị cho JWT_SECRET_KEY.
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
# Gán giá trị cho JWT_ALGORITHM.
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
# Gán giá trị cho OPENROUTER_API_KEY.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
# Gán giá trị cho OPENROUTER_MODEL.
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "xiaomi/mimo-v2.6-flash").strip()
# Gán giá trị cho OPENROUTER_MAX_TOKENS.
OPENROUTER_MAX_TOKENS = int(os.getenv("OPENROUTER_MAX_TOKENS", "800"))
# Gán giá trị cho OPENROUTER_TIMEOUT_SECONDS.
OPENROUTER_TIMEOUT_SECONDS = float(os.getenv("OPENROUTER_TIMEOUT_SECONDS", "30"))
# Gán giá trị cho CORS_ORIGINS.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]


# Định nghĩa hàm psycopg_dsn và các bước xử lý của hàm.
def psycopg_dsn() -> str:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not DATABASE_URL:
        # Báo lỗi để nơi gọi xử lý.
        raise RuntimeError("DATABASE_URL is not configured for the chatbot service")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if DATABASE_URL.startswith("postgresql+psycopg://"):
        # Trả kết quả cho nơi gọi hàm.
        return DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        # Trả kết quả cho nơi gọi hàm.
        return DATABASE_URL
    # Báo lỗi để nơi gọi xử lý.
    raise RuntimeError("Chatbot DATABASE_URL must use PostgreSQL")
