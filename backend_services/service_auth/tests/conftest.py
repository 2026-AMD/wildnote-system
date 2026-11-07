"""Test bootstrap.

Environment variables are set BEFORE any app import so ``app.config``
(and the engine created from it) picks the SQLite test database up.
The service keeps working on PostgreSQL in real deployments; here we
exercise the same code paths on SQLite (config auto-clears the auth
schema for sqlite URLs).
"""
import os
import pathlib
import sys

_SERVICE_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_SERVICE_ROOT))

_TEST_DB = pathlib.Path(
    os.environ.get(
        "AUTH_TEST_DB_PATH",
        str(pathlib.Path(__file__).parent / "test_auth.db"),
    )
)
if _TEST_DB.exists():
    _TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ["JWT_SECRET_KEY"] = "test-secret"
os.environ["AUTH_DEV_MODE"] = "1"
os.environ["AUTH_SIGNOUT_COOLDOWN_DAYS"] = "7"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.email_sender import outbox  # noqa: E402
from app.db.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(bind=engine)


@pytest.fixture()
def client():
    outbox.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def otp_outbox():
    return outbox
