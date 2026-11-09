# tests/test_reports_gate.py
# Content reports moderation is permission-scoped, not role-scoped:
# any principal holding a community moderation permission may review reports,
# and a community_manager whose permissions were revoked may not.

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import authentication  # noqa: E402
from app.main import app  # noqa: E402
from app.routes import admin  # noqa: E402

client = TestClient(app)


class _FakeCursor:
    def __init__(self, fetchone_value=(0,)):
        self._fetchone_value = fetchone_value
        self.description = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, *args, **kwargs):
        return None

    def fetchall(self):
        return []

    def fetchone(self):
        return self._fetchone_value


class _FakeConnection:
    def __init__(self, fetchone_value=(0,)):
        self._fetchone_value = fetchone_value

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def cursor(self):
        return _FakeCursor(self._fetchone_value)


class _FakePsycopg:
    def __init__(self, fetchone_value=(0,)):
        self._fetchone_value = fetchone_value

    def connect(self, *args, **kwargs):
        return _FakeConnection(self._fetchone_value)


def _login_as(monkeypatch, roles, permissions, fetchone_value=(0,)):
    """Override the JWT principal and stub out the reports SQL."""
    monkeypatch.setitem(
        app.dependency_overrides,
        authentication.current_principal,
        lambda: {
            "id": "00000000-0000-0000-0000-0000000000aa",
            "email": "tester@example.com",
            "roles": list(roles),
            "permissions": list(permissions),
        },
    )
    monkeypatch.setattr(admin, "get_dsn", lambda: "postgresql://test")
    monkeypatch.setattr(admin, "psycopg", _FakePsycopg(fetchone_value))


# ---------- GET /admin/reports ----------

def test_reports_allowed_by_permission_even_without_community_role(monkeypatch):
    # RED: require_roles("community_manager") denies this principal today,
    # although it holds community.posts.moderate.
    _login_as(monkeypatch, roles=["customer"], permissions=["community.posts.moderate"])
    resp = client.get("/admin/reports", params={"status": "open"})
    assert resp.status_code == 200


def test_reports_allowed_for_comments_permission_only(monkeypatch):
    _login_as(
        monkeypatch,
        roles=["customer"],
        permissions=["community.comments.moderate"],
    )
    resp = client.get("/admin/reports", params={"status": "open"})
    assert resp.status_code == 200


def test_reports_allowed_for_super_admin_without_explicit_permission(monkeypatch):
    _login_as(monkeypatch, roles=["super_admin"], permissions=[])
    resp = client.get("/admin/reports", params={"status": "open"})
    assert resp.status_code == 200


def test_reports_denied_when_community_role_lost_its_permission(monkeypatch):
    # RED: require_roles("community_manager") allows this principal today,
    # even though the role no longer holds any moderation permission.
    _login_as(monkeypatch, roles=["community_manager"], permissions=[])
    resp = client.get("/admin/reports", params={"status": "open"})
    assert resp.status_code == 403


def test_reports_denied_for_unrelated_role(monkeypatch):
    _login_as(
        monkeypatch,
        roles=["science_moderator"],
        permissions=["biodiversity.observations.review"],
    )
    resp = client.get("/admin/reports", params={"status": "open"})
    assert resp.status_code == 403


# ---------- PATCH /admin/reports/{id} ----------

def test_report_review_allowed_by_permission(monkeypatch):
    # fetchone -> None makes the handler answer 404, which proves the
    # request passed the permission gate and reached the SQL layer.
    _login_as(
        monkeypatch,
        roles=["customer"],
        permissions=["community.posts.moderate"],
        fetchone_value=None,
    )
    resp = client.patch(
        "/admin/reports/11111111-1111-1111-1111-111111111111",
        json={"status": "in_review"},
    )
    assert resp.status_code == 404


def test_report_review_denied_without_permission(monkeypatch):
    _login_as(monkeypatch, roles=["community_manager"], permissions=[])
    resp = client.patch(
        "/admin/reports/11111111-1111-1111-1111-111111111111",
        json={"status": "in_review"},
    )
    assert resp.status_code == 403
