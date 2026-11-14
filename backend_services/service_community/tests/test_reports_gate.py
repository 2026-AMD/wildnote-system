# tests/test_reports_gate.py
# Content reports moderation is permission-scoped, not role-scoped:
# any principal holding a community moderation permission may review reports,
# and a community_manager whose permissions were revoked may not.

# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Gọi sys.path.insert để thực hiện bước xử lý.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Nạp thành phần cần dùng: authentication.
from app.core import authentication  # noqa: E402
# Nạp thành phần cần dùng: app.
from app.main import app  # noqa: E402
# Nạp thành phần cần dùng: admin.
from app.routes import admin  # noqa: E402

# Gán giá trị cho client.
client = TestClient(app)


# Định nghĩa lớp _FakeCursor để nhóm dữ liệu và hành vi liên quan.
class _FakeCursor:
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, fetchone_value=(0,)):
        # Gán giá trị cho self._fetchone_value.
        self._fetchone_value = fetchone_value
        # Gán giá trị cho self.description.
        self.description = None

    # Định nghĩa hàm __enter__ và các bước xử lý của hàm.
    def __enter__(self):
        # Trả kết quả cho nơi gọi hàm.
        return self

    # Định nghĩa hàm __exit__ và các bước xử lý của hàm.
    def __exit__(self, *exc):
        # Trả kết quả cho nơi gọi hàm.
        return False

    # Định nghĩa hàm execute và các bước xử lý của hàm.
    def execute(self, *args, **kwargs):
        # Trả kết quả cho nơi gọi hàm.
        return None

    # Định nghĩa hàm fetchall và các bước xử lý của hàm.
    def fetchall(self):
        # Trả kết quả cho nơi gọi hàm.
        return []

    # Định nghĩa hàm fetchone và các bước xử lý của hàm.
    def fetchone(self):
        # Trả kết quả cho nơi gọi hàm.
        return self._fetchone_value


# Định nghĩa lớp _FakeConnection để nhóm dữ liệu và hành vi liên quan.
class _FakeConnection:
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, fetchone_value=(0,)):
        # Gán giá trị cho self._fetchone_value.
        self._fetchone_value = fetchone_value

    # Định nghĩa hàm __enter__ và các bước xử lý của hàm.
    def __enter__(self):
        # Trả kết quả cho nơi gọi hàm.
        return self

    # Định nghĩa hàm __exit__ và các bước xử lý của hàm.
    def __exit__(self, *exc):
        # Trả kết quả cho nơi gọi hàm.
        return False

    # Định nghĩa hàm cursor và các bước xử lý của hàm.
    def cursor(self):
        # Trả kết quả cho nơi gọi hàm.
        return _FakeCursor(self._fetchone_value)


# Định nghĩa lớp _FakePsycopg để nhóm dữ liệu và hành vi liên quan.
class _FakePsycopg:
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, fetchone_value=(0,)):
        # Gán giá trị cho self._fetchone_value.
        self._fetchone_value = fetchone_value

    # Định nghĩa hàm connect và các bước xử lý của hàm.
    def connect(self, *args, **kwargs):
        # Trả kết quả cho nơi gọi hàm.
        return _FakeConnection(self._fetchone_value)


# Định nghĩa hàm _login_as và các bước xử lý của hàm.
def _login_as(monkeypatch, roles, permissions, fetchone_value=(0,)):
    """Override the JWT principal and stub out the reports SQL."""
    # Gọi monkeypatch.setitem để thực hiện bước xử lý.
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
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(admin, "get_dsn", lambda: "postgresql://test")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(admin, "psycopg", _FakePsycopg(fetchone_value))


# ---------- GET /admin/reports ----------

# Định nghĩa hàm test_reports_allowed_by_permission_even_without_community_role và các bước xử lý của hàm.
def test_reports_allowed_by_permission_even_without_community_role(monkeypatch):
    # RED: require_roles("community_manager") denies this principal today,
    # although it holds community.posts.moderate.
    _login_as(monkeypatch, roles=["customer"], permissions=["community.posts.moderate"])
    # Gán giá trị cho resp.
    resp = client.get("/admin/reports", params={"status": "open"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200


# Định nghĩa hàm test_reports_allowed_for_comments_permission_only và các bước xử lý của hàm.
def test_reports_allowed_for_comments_permission_only(monkeypatch):
    # Gọi _login_as để thực hiện bước xử lý.
    _login_as(
        monkeypatch,
        roles=["customer"],
        permissions=["community.comments.moderate"],
    )
    # Gán giá trị cho resp.
    resp = client.get("/admin/reports", params={"status": "open"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200


# Định nghĩa hàm test_reports_allowed_for_super_admin_without_explicit_permission và các bước xử lý của hàm.
def test_reports_allowed_for_super_admin_without_explicit_permission(monkeypatch):
    # Gọi _login_as để thực hiện bước xử lý.
    _login_as(monkeypatch, roles=["super_admin"], permissions=[])
    # Gán giá trị cho resp.
    resp = client.get("/admin/reports", params={"status": "open"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 200


# Định nghĩa hàm test_reports_denied_when_community_role_lost_its_permission và các bước xử lý của hàm.
def test_reports_denied_when_community_role_lost_its_permission(monkeypatch):
    # RED: require_roles("community_manager") allows this principal today,
    # even though the role no longer holds any moderation permission.
    _login_as(monkeypatch, roles=["community_manager"], permissions=[])
    # Gán giá trị cho resp.
    resp = client.get("/admin/reports", params={"status": "open"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 403


# Định nghĩa hàm test_reports_denied_for_unrelated_role và các bước xử lý của hàm.
def test_reports_denied_for_unrelated_role(monkeypatch):
    # Gọi _login_as để thực hiện bước xử lý.
    _login_as(
        monkeypatch,
        roles=["science_moderator"],
        permissions=["biodiversity.observations.review"],
    )
    # Gán giá trị cho resp.
    resp = client.get("/admin/reports", params={"status": "open"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 403


# ---------- PATCH /admin/reports/{id} ----------

# Định nghĩa hàm test_report_review_allowed_by_permission và các bước xử lý của hàm.
def test_report_review_allowed_by_permission(monkeypatch):
    # fetchone -> None makes the handler answer 404, which proves the
    # request passed the permission gate and reached the SQL layer.
    _login_as(
        monkeypatch,
        roles=["customer"],
        permissions=["community.posts.moderate"],
        fetchone_value=None,
    )
    # Gán giá trị cho resp.
    resp = client.patch(
        "/admin/reports/11111111-1111-1111-1111-111111111111",
        json={"status": "in_review"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 404


# Định nghĩa hàm test_report_review_denied_without_permission và các bước xử lý của hàm.
def test_report_review_denied_without_permission(monkeypatch):
    # Gọi _login_as để thực hiện bước xử lý.
    _login_as(monkeypatch, roles=["community_manager"], permissions=[])
    # Gán giá trị cho resp.
    resp = client.patch(
        "/admin/reports/11111111-1111-1111-1111-111111111111",
        json={"status": "in_review"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert resp.status_code == 403
