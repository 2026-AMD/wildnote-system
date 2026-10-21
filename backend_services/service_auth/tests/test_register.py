# tests/test_register.py
# Kiểm thử sau khi rà soát: register KHÔNG tự xác minh email,
# KHÔNG tạo role, KHÔNG cấp is_internal_admin; verify_required_roles
# chỉ ĐỌC cấu hình RBAC (thiếu role -> lỗi rõ ràng, không insert).

import uuid
from unittest import mock

import pytest
from fastapi import HTTPException

from app.db.models_user import Role, User, UserRole
from app.routes.auth import (
    REQUIRED_ROLE_CODES,
    RegisterRequest,
    bootstrap_admin,
    register,
    verify_required_roles,
)

from .conftest import make_user

ALL_ROLES = set(REQUIRED_ROLE_CODES)


def _literal_where_value(stmt) -> object:
    """Lấy giá trị so sánh trong WHERE (vd: email, role code)."""
    clause = stmt.whereclause
    right = getattr(clause, "right", None)
    return getattr(right, "value", None)


class FakeRegisterSession:
    """Session giả cho register()/verify()/bootstrap - KHÔNG đụng DB thật."""

    def __init__(
        self,
        existing_user_emails: tuple[str, ...] = (),
        role_codes: set[str] | None = None,
    ) -> None:
        self.users = {
            email: make_user(email, is_verified=True)
            for email in existing_user_emails
        }
        self.role_codes = ALL_ROLES if role_codes is None else role_codes
        self.added: list[object] = []
        # role do scalar() trả về (register/verify KHÔNG db.add role nào)
        self.roles_by_id: dict = {}
        self.committed = False
        self.rolled_back = False

    def scalar(self, stmt):
        entity = stmt.column_descriptions[0]["entity"]
        value = _literal_where_value(stmt)
        if entity is User:
            return self.users.get(value)
        if entity is Role:
            if value in self.role_codes:
                role = Role(
                    id=uuid.uuid4(),
                    code=value,
                    name=value.title(),
                )
                self.roles_by_id[role.id] = role
                return role
            return None
        raise AssertionError(f"scalar() với entity lạ: {entity}")

    def scalars(self, stmt):
        class _Result:
            def __init__(self, items):
                self._items = items

            def all(self):
                return list(self._items)

        entity = stmt.column_descriptions[0]["entity"]
        if entity is Role:  # select(Role.code)...
            wanted = getattr(stmt.whereclause, "right", None)
            # WHERE role.code IN (...) -> values nằm trong BindParameter
            bind = getattr(wanted, "value", None)
            if isinstance(bind, (list, tuple, set)):
                items = [c for c in bind if c in self.role_codes]
            else:
                items = [c for c in ALL_ROLES if c in self.role_codes]
            return _Result(items)
        raise AssertionError(f"scalars() với entity lạ: {entity}")

    def add(self, obj) -> None:
        self.added.append(obj)
        if isinstance(obj, (User, Role)) and obj.id is None:
            obj.id = uuid.uuid4()

    def flush(self) -> None:
        for obj in self.added:
            if isinstance(obj, (User, Role)) and obj.id is None:
                obj.id = uuid.uuid4()

    def commit(self) -> None:
        self.committed = True

    def refresh(self, obj) -> None:
        # Gán relationship roles cho user_payload() theo các link UserRole
        if isinstance(obj, User):
            link_role_ids = [
                link.role_id
                for link in self.added
                if isinstance(link, UserRole)
                and link.user_id == obj.id
            ]
            obj.roles = [
                self.roles_by_id[rid]
                for rid in link_role_ids
                if rid in self.roles_by_id
            ]
            # Mô phỏng server default của PostgreSQL (users.is_active = true)
            if obj.is_active is None:
                obj.is_active = True

    def rollback(self) -> None:
        self.rolled_back = True


# 1. Customer đăng ký mới -> is_verified = False
def test_register_creates_unverified_customer():
    db = FakeRegisterSession()
    body = RegisterRequest(
        email="khach-moi@example.com",
        password="MatKhau123!",
        display_name="Khach Moi",
    )

    result = register(body, db=db)

    assert result["is_verified"] is False
    assert result["roles"] == ["customer"]
    assert result["is_active"] is True
    assert "password_hash" not in result

    created = next(u for u in db.added if isinstance(u, User))
    assert created.is_verified is False
    # customer KHÔNG thể có is_internal_admin (chỉ provision_admin.py đặt)
    assert not created.is_internal_admin
    assert db.committed is True


# 2. Không tự tạo role: register chỉ DÙNG role customer đã seed
def test_register_uses_seeded_role_and_creates_nothing():
    db = FakeRegisterSession()
    body = RegisterRequest(
        email="khach-moi@example.com",
        password="MatKhau123!",
        display_name="Khach Moi",
    )

    register(body, db=db)

    added_roles = [o for o in db.added if isinstance(o, Role)]
    assert added_roles == [], "register không được insert role nào"
    added_links = [o for o in db.added if isinstance(o, UserRole)]
    assert len(added_links) == 1


# 3. Thiếu role customer -> lỗi cấu hình rõ ràng, KHÔNG tạo user
def test_register_fails_loud_when_role_missing():
    db = FakeRegisterSession(role_codes=set())  # thiếu toàn bộ role
    body = RegisterRequest(
        email="khach-moi@example.com",
        password="MatKhau123!",
        display_name="Khach Moi",
    )

    with pytest.raises(RuntimeError) as exc:
        register(body, db=db)

    assert "customer" in str(exc.value)
    assert not any(isinstance(o, User) for o in db.added)
    assert db.rolled_back is True


# 4. Email trùng -> 409
def test_register_duplicate_email_conflict():
    db = FakeRegisterSession(
        existing_user_emails=("khach-cu@example.com",)
    )
    body = RegisterRequest(
        email="khach-cu@example.com",
        password="MatKhau123!",
        display_name="Khach Cu",
    )

    with pytest.raises(HTTPException) as exc:
        register(body, db=db)

    assert exc.value.status_code == 409


# 5. Customer vừa đăng ký (is_verified=False) -> /auth/login từ chối 403
def test_unverified_customer_cannot_login(client, fake_db):
    fake_db.add(
        make_user(
            "khach-moi@wildnote.test",
            roles=("customer",),
            is_verified=False,
        )
    )
    resp = client.post(
        "/auth/login",
        json={
            "email": "khach-moi@wildnote.test",
            "password": "Correct-Horse-123!",
        },
    )
    assert resp.status_code == 403
    assert "xác minh" in resp.json()["detail"].lower()


# ---------- verify_required_roles: chỉ ĐỌC, không tạo role ----------

def test_verify_required_roles_passes_with_all_roles():
    db = FakeRegisterSession()
    verify_required_roles(db)  # không raise = OK (4 role đã seed)


def test_verify_required_roles_raises_with_clear_message():
    db = FakeRegisterSession(
        role_codes={"customer", "community_manager"}  # thiếu 2 role
    )

    with pytest.raises(RuntimeError) as exc:
        verify_required_roles(db)

    message = str(exc.value)
    assert "science_moderator" in message
    assert "super_admin" in message
    assert "03_seed_rbac" in message  # hướng dẫn khắc phục rõ ràng


# ---------- bootstrap_admin: không tự cấp quyền Admin ----------

def test_bootstrap_admin_disabled_without_env(monkeypatch):
    monkeypatch.delenv("BOOTSTRAP_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD", raising=False)
    db = FakeRegisterSession()

    bootstrap_admin(db)  # không env -> return, không ghi gì

    assert db.added == []
    assert db.committed is False


def test_bootstrap_admin_refuses_to_create_role(monkeypatch):
    """Env có sẵn nhưng role 'admin' chưa tồn tại -> lỗi, không tạo role."""
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "boss@wildnote.test")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "MatKhauRatDai123!")
    # role_codes không chứa "admin" (DB thật cũng không có role admin)
    db = FakeRegisterSession(role_codes=set(ALL_ROLES))

    with pytest.raises(RuntimeError) as exc:
        bootstrap_admin(db)

    assert "admin" in str(exc.value)
    assert not any(isinstance(o, User) for o in db.added)
    assert not any(isinstance(o, Role) for o in db.added)


# ---------- startup không ghi dữ liệu ----------

def test_lifespan_only_reads(monkeypatch):
    """Lifespan mới chỉ gọi verify_required_roles (đọc) qua SessionLocal."""
    import app.main as main_module

    calls: list[str] = []

    class _FakeCtx:
        def __enter__(self):
            calls.append("session")
            return mock.MagicMock()

        def __exit__(self, *args):
            return False

    def _fake_verify(db):
        calls.append("verify")

    monkeypatch.setattr(main_module, "SessionLocal", lambda: _FakeCtx())
    monkeypatch.setattr(main_module, "verify_required_roles", _fake_verify)

    with mock.patch("app.main.SessionLocal", lambda: _FakeCtx()), \
            mock.patch("app.main.verify_required_roles", _fake_verify):
        from fastapi.testclient import TestClient
        with TestClient(main_module.app):
            pass

    assert calls == ["session", "verify"], (
        "Lifespan phải chỉ mở session + verify (đọc), không thao tác khác"
    )
