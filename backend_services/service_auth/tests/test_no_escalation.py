# tests/test_no_escalation.py
# Case 16: không thể tự nâng quyền (self-escalation) qua API công khai.

import re
from pathlib import Path

from fastapi.routing import APIRoute

from app.main import app

APP_DIR = Path(__file__).resolve().parents[1] / "app"

# Tập endpoint công khai được phép tồn tại của service_auth
# (feature/auth-service + origin/main sau khi merge).
ALLOWED_ROUTES = {
    ("GET", "/health"),
    # feature/auth-service
    ("POST", "/auth/login"),
    ("GET", "/auth/me"),
    ("GET", "/auth/admin/science/overview"),
    ("GET", "/auth/admin/community/overview"),
    # origin/main
    ("POST", "/auth/register"),
    ("PATCH", "/auth/me"),
    ("GET", "/admin/users"),
    ("GET", "/admin/users/{user_id}"),
    ("PATCH", "/admin/users/{user_id}"),
    ("POST", "/admin/users/{user_id}/deactivate"),
    ("POST", "/admin/users/{user_id}/activate"),
}


def iter_api_routes(routes=None):
    """Duyệt đệ quy toàn bộ APIRoute.

    FastAPI >= 0.153 (starlette 1.9) đăng ký router qua wrapper
    _IncludedRouter thay vì flatten vào app.routes -> phải đệ quy
    qua original_router để thấy đủ mọi endpoint.
    """
    for route in app.routes if routes is None else routes:
        if isinstance(route, APIRoute):
            yield route
        else:
            inner = getattr(route, "original_router", None)
            if inner is not None:
                yield from iter_api_routes(inner.routes)


def public_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for route in iter_api_routes():
        for method in route.methods:
            if method in ("HEAD", "OPTIONS"):
                continue
            routes.add((method, route.path))
    return routes


def test_only_expected_public_endpoints_exist():
    """Không có endpoint lạ ngoài tập được phê duyệt của hai nhánh."""
    routes = public_routes()
    # Đảm bảo đọc được đủ routes của cả hai nhánh (không sót router)
    expected_present = {
        ("POST", "/auth/login"),
        ("POST", "/auth/register"),
        ("GET", "/admin/users"),
        ("GET", "/auth/admin/science/overview"),
    }
    missing = expected_present - routes
    assert not missing, f"Không thấy endpoint của nhánh đã merge: {missing}"

    unexpected = routes - ALLOWED_ROUTES
    assert not unexpected, f"Có endpoint lạ không được phê duyệt: {unexpected}"


def test_no_endpoint_accepts_role_or_permission_input():
    """Không endpoint nào nhận role/permission/is_internal_admin từ client."""
    checked = 0
    for route in iter_api_routes():
        if route.path == "/auth/login":
            continue  # login chỉ nhận email/password
        source = str(route.body_field) if route.body_field else ""
        for forbidden in ("is_internal_admin", "permission", "roles"):
            assert forbidden not in source, (
                f"Route {route.path} nhận input chứa '{forbidden}'"
            )
        checked += 1
    assert checked >= 10, f"Chỉ kiểm tra được {checked} routes - duyệt thiếu"


def test_is_internal_admin_never_written_in_app_code():
    """Chỉ script cấp phát (scripts/) mới được đặt is_internal_admin=True.

    Thư mục app/ (API công khai) không được ghi cột này ở bất kỳ đâu.
    """
    pattern = re.compile(r"is_internal_admin\s*=\s*(?:True|true)")
    offenders: list[str] = []
    for py_file in APP_DIR.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for line_no, line in enumerate(content.splitlines(), start=1):
            if pattern.search(line):
                offenders.append(f"{py_file}:{line_no}: {line.strip()}")
    assert not offenders, (
        "app/ không được gán is_internal_admin=True:\n" + "\n".join(offenders)
    )


def test_login_and_me_responses_do_not_leak_secrets():
    """Schema response không chứa mật khẩu/hash/secret."""
    from app.routes.auth import LoginResponse, MeResponse

    for model in (LoginResponse, MeResponse):
        fields = set(model.model_fields)
        for forbidden in ("password", "password_hash", "jwt_secret", "secret"):
            assert forbidden not in fields
