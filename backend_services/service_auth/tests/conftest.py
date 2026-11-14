"""Test bootstrap.

Environment variables are set BEFORE any app import so ``app.config``
(and the engine created from it) picks the SQLite test database up.
The service keeps working on PostgreSQL in real deployments; here we
exercise the same code paths on SQLite (config auto-clears the auth
schema for sqlite URLs).
"""
# Nạp thành phần cần dùng: os.
import os
# Nạp thành phần cần dùng: pathlib.
import pathlib
# Nạp thành phần cần dùng: sys.
import sys

# Gán giá trị cho _SERVICE_ROOT.
_SERVICE_ROOT = pathlib.Path(__file__).resolve().parents[1]
# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(_SERVICE_ROOT))

# Gán giá trị cho _TEST_DB.
_TEST_DB = pathlib.Path(
    os.environ.get(
        "AUTH_TEST_DB_PATH",
        str(pathlib.Path(__file__).parent / "test_auth.db"),
    )
)
# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if _TEST_DB.exists():
    # Gọi _TEST_DB.unlink để thực hiện bước xử lý.
    _TEST_DB.unlink()

# Gán giá trị cho os.environ['DATABASE_URL'].
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
# Gán giá trị cho os.environ['JWT_SECRET_KEY'].
os.environ["JWT_SECRET_KEY"] = "test-secret"
# Gán giá trị cho os.environ['AUTH_DEV_MODE'].
os.environ["AUTH_DEV_MODE"] = "1"
# Gán giá trị cho os.environ['AUTH_SIGNOUT_COOLDOWN_DAYS'].
os.environ["AUTH_SIGNOUT_COOLDOWN_DAYS"] = "7"
# Gán giá trị cho os.environ['BOOTSTRAP_ADMIN_EMAIL'].
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
# Gán giá trị cho os.environ['BOOTSTRAP_ADMIN_PASSWORD'].
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

# Nạp thành phần cần dùng: pytest.
import pytest  # noqa: E402
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient  # noqa: E402

# Nạp thành phần cần dùng: outbox.
from app.core.email_sender import outbox  # noqa: E402
# Nạp thành phần cần dùng: Base, engine.
from app.db.database import Base, engine  # noqa: E402
# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402

# Gọi Base.metadata.create_all để thực hiện bước xử lý.
Base.metadata.create_all(bind=engine)


@pytest.fixture()
def client():
    # Gọi outbox.clear để thực hiện bước xử lý.
    outbox.clear()
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with TestClient(app) as test_client:
        # Đánh giá biểu thức tại bước này.
        yield test_client


@pytest.fixture()
def otp_outbox():
    # Trả kết quả cho nơi gọi hàm.
    return outbox
