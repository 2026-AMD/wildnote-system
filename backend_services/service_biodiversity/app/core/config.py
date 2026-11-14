# config.py — cau hinh DB chung cho service_biodiversity (dev local + Docker)
#
# Uu tien bien moi truong (Docker/compose). Neu thieu, fallback doc
# backend_services/service_auth/.env (noi dang chua DB_* cua moi truong dev).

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

# Gán giá trị cho _DB_KEYS.
_DB_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


# Định nghĩa hàm _load_fallback_env và các bước xử lý của hàm.
def _load_fallback_env() -> None:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if AUTH_ENV is None or not AUTH_ENV.exists():
        # Trả kết quả cho nơi gọi hàm.
        return
    # Duyệt lần lượt các phần tử qua line.
    for line in AUTH_ENV.read_text(encoding="utf-8").splitlines():
        # Gán giá trị cho line.
        line = line.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if line and not line.startswith("#") and "=" in line:
            # Gán giá trị cho (k, v).
            k, v = line.split("=", 1)
            # Gán giá trị cho k.
            k = k.strip()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if k in _DB_KEYS and not os.environ.get(k):
                # Gán giá trị cho os.environ[k].
                os.environ[k] = v.strip().strip('"').strip("'")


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
