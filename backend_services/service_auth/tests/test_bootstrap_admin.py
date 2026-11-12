"""bootstrap_admin must be idempotent on BOTH email and username.

Regression: a DB where the account ``admin`` exists under a different
email made bootstrap INSERT a second ``admin`` and crash the service on
startup (unique constraint uq_auth_users_username_lower) -> gateway 502
-> the app showed "Social sign-in is unavailable".
"""
import pytest

from app.db.database import SessionLocal
from app.db.models_user import User
from app.routes import auth as auth_module
from app.routes.schemas import normalize_admin_username
from sqlalchemy import select


@pytest.fixture()
def bootstrap_config(monkeypatch):
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_EMAIL", "admin@wildnote.local")
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_PASSWORD", "Wildnote2026!")
    monkeypatch.setattr(auth_module.config, "BOOTSTRAP_ADMIN_USERNAME", "admin")
    # The test database is shared across the session: start each test clean.
    with SessionLocal() as db:
        for user in db.scalars(
            select(User).where(User.username == normalize_admin_username("admin"))
        ).all():
            db.delete(user)
        db.commit()
    yield


def _count_users(db, username: str) -> int:
    rows = db.scalars(
        select(User).where(User.username == normalize_admin_username(username))
    ).all()
    return len(rows)


def test_bootstrap_skips_when_username_taken_by_other_email(bootstrap_config):
    """An existing ``admin`` account (different email) must not be duplicated."""
    with SessionLocal() as db:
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
        db.commit()

        # Must not raise IntegrityError (unique constraint on username).
        auth_module.bootstrap_admin(db)

        assert _count_users(db, "admin") == 1

    with SessionLocal() as db:
        assert _count_users(db, "admin") == 1


def test_bootstrap_creates_admin_when_absent(bootstrap_config):
    """Fresh database: the bootstrap admin is still created exactly once."""
    with SessionLocal() as db:
        assert _count_users(db, "admin") == 0

        auth_module.bootstrap_admin(db)
        assert _count_users(db, "admin") == 1

        # Second run is a no-op.
        auth_module.bootstrap_admin(db)
        assert _count_users(db, "admin") == 1
