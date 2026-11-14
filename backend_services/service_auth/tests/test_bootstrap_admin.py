"""bootstrap_admin must be idempotent on BOTH email and username.

Regression: a DB where the account ``admin`` exists under a different
email made bootstrap INSERT a second ``admin`` and crash the service on
startup (unique constraint uq_auth_users_username_lower) -> gateway 502
-> the app showed "Social sign-in is unavailable".
"""
# Nạp thành phần cần dùng: pytest.
import pytest

# Nạp thành phần cần dùng: SessionLocal.
from app.db.database import SessionLocal
# Nạp thành phần cần dùng: User.
from app.db.models_user import User
# Nạp thành phần cần dùng: auth.
from app.routes import auth as auth_module
# Nạp thành phần cần dùng: normalize_admin_username.
from app.routes.schemas import normalize_admin_username
# Nạp thành phần cần dùng: select.
from sqlalchemy import select


@pytest.fixture()
def bootstrap_config(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_EMAIL", "admin@wildnote.local")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_PASSWORD", "Wildnote2026!")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_USERNAME", "admin")
    # The test database is shared across the session: start each test clean.
    with SessionLocal() as db:
        # Duyệt lần lượt các phần tử qua user.
        for user in db.scalars(
            select(User).where(User.username == normalize_admin_username("admin"))
        ).all():
            # Gọi db.delete để thực hiện bước xử lý.
            db.delete(user)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    # Đánh giá biểu thức tại bước này.
    yield


# Định nghĩa hàm _count_users và các bước xử lý của hàm.
def _count_users(db, username: str) -> int:
    # Gán giá trị cho rows.
    rows = db.scalars(
        select(User).where(User.username == normalize_admin_username(username))
    ).all()
    # Trả kết quả cho nơi gọi hàm.
    return len(rows)


# Định nghĩa hàm test_bootstrap_skips_when_username_taken_by_other_email và các bước xử lý của hàm.
def test_bootstrap_skips_when_username_taken_by_other_email(bootstrap_config):
    """An existing ``admin`` account (different email) must not be duplicated."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gọi db.add để thực hiện bước xử lý.
        db.add(
            User(
                username="admin",
                email="admin.test9876@gmail.com",
                password_hash="irrelevant",
                display_name="Existing Admin",
                is_active=True,
                is_verified=True,
            )
        )
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()

        # Must not raise IntegrityError (unique constraint on username).
        auth_module.bootstrap_admin(db)

        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert _count_users(db, "admin") == 1

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert _count_users(db, "admin") == 1


# Định nghĩa hàm test_bootstrap_creates_admin_when_absent và các bước xử lý của hàm.
def test_bootstrap_creates_admin_when_absent(bootstrap_config):
    """Fresh database: the bootstrap admin is still created exactly once."""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert _count_users(db, "admin") == 0

        # Gọi auth_module.bootstrap_admin để thực hiện bước xử lý.
        auth_module.bootstrap_admin(db)
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert _count_users(db, "admin") == 1

        # Second run is a no-op.
        auth_module.bootstrap_admin(db)
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert _count_users(db, "admin") == 1
