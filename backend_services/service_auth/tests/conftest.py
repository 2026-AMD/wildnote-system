# tests/conftest.py
# Cấu hình chung cho bộ test service_auth.
#
# Nguyên tắc an toàn:
# - KHÔNG kết nối PostgreSQL thật. Toàn bộ truy vấn DB được thay bằng
#   FakeAuthDB in-memory (patch vào app.db.repo).
# - Secret JWT dùng cho test là giá trị giả, không phải secret thật.

import os
import uuid
from unittest import mock

# Phải set TRƯỚC khi import app.* để Settings ưu tiên biến môi trường
os.environ.setdefault("JWT_SECRET_KEY", "unit-test-secret-not-real")
os.environ.setdefault("DB_PASSWORD", "unit-test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.rate_limit import login_rate_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database import get_db  # noqa: E402
from app.db import repo  # noqa: E402
from app.db.models_user import User  # noqa: E402
from app.main import app  # noqa: E402

# Permission mẫu khớp dữ liệu RBAC thật trong PostgreSQL
SCIENCE_PERMISSIONS = {
    "biodiversity.media.manage",
    "biodiversity.observations.review",
    "biodiversity.species.approve",
    "biodiversity.species.create",
    "biodiversity.species.update",
}
COMMUNITY_PERMISSIONS = {
    "community.challenges.manage",
    "community.comments.moderate",
    "community.events.manage",
    "community.posts.moderate",
}


def make_user(
    email: str,
    *,
    password: str | None = "Correct-Horse-123!",
    roles: tuple[str, ...] = (),
    permissions: frozenset[str] | set[str] = frozenset(),
    is_active: bool = True,
    is_verified: bool = False,
    is_internal_admin: bool = False,
) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password(password) if password else None,
        display_name=email.split("@")[0].title(),
        is_active=is_active,
        is_verified=is_verified,
        is_internal_admin=is_internal_admin,
    )
    # Ghi nhớ role/permission mẫu; FakeAuthDB.add() sẽ dùng khi đăng ký
    user._test_roles = tuple(roles)
    user._test_perms = set(permissions)
    return user


class FakeAuthDB:
    """Kho user/role/permission in-memory thay thế PostgreSQL."""

    def __init__(self) -> None:
        self.users: dict[uuid.UUID, User] = {}
        self.roles_by_user: dict[uuid.UUID, list[str]] = {}
        self.permissions_by_user: dict[uuid.UUID, set[str]] = {}

    def add(
        self,
        user: User,
        roles: tuple[str, ...] | None = None,
        permissions: set[str] | frozenset[str] | None = None,
    ) -> User:
        if roles is None:
            roles = getattr(user, "_test_roles", ())
        if permissions is None:
            permissions = getattr(user, "_test_perms", set())
        self.users[user.id] = user
        self.roles_by_user[user.id] = list(roles)
        self.permissions_by_user[user.id] = set(permissions)
        return user

    # --- các hàm khớp ký repo.* (db là tham số giữ chỗ) ---

    def find_user_by_email(self, db, email: str) -> User | None:
        key = email.strip().lower()
        for user in self.users.values():
            if user.email == key:
                return user
        return None

    def get_user_by_id(self, db, user_id: uuid.UUID) -> User | None:
        return self.users.get(user_id)

    def get_user_roles(self, db, user_id: uuid.UUID) -> list[str]:
        return list(self.roles_by_user.get(user_id, []))

    def get_user_permissions(self, db, user_id: uuid.UUID) -> set[str]:
        return set(self.permissions_by_user.get(user_id, set()))

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(repo, "find_user_by_email", self.find_user_by_email)
        monkeypatch.setattr(repo, "get_user_by_id", self.get_user_by_id)
        monkeypatch.setattr(repo, "get_user_roles", self.get_user_roles)
        monkeypatch.setattr(repo, "get_user_permissions", self.get_user_permissions)


@pytest.fixture
def fake_db() -> FakeAuthDB:
    return FakeAuthDB()


@pytest.fixture
def client(fake_db: FakeAuthDB, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    fake_db.install(monkeypatch)
    # Không tạo session thật; mọi truy vấn đã được patch
    app.dependency_overrides[get_db] = lambda: None
    login_rate_limiter._failures.clear()
    # Tắt truy cập DB thật khi test: lifespan mới chỉ gọi
    # verify_required_roles(SessionLocal) -> patch cả hai để test
    # KHÔNG ghi/không đọc database Wildnote thật.
    with mock.patch("app.main.verify_required_roles"), \
            mock.patch("app.main.SessionLocal"):
        with TestClient(app) as test_client:
            yield test_client
    app.dependency_overrides.clear()
    login_rate_limiter._failures.clear()


@pytest.fixture
def science_admin(fake_db: FakeAuthDB) -> User:
    return fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=("science_moderator",),
            permissions=SCIENCE_PERMISSIONS,
            is_internal_admin=True,
        )
    )


@pytest.fixture
def community_admin(fake_db: FakeAuthDB) -> User:
    return fake_db.add(
        make_user(
            "community@wildnote.test",
            roles=("community_manager",),
            permissions=COMMUNITY_PERMISSIONS,
            is_internal_admin=True,
        )
    )
