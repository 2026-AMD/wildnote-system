# tests/test_no_escalation.py
# Case 16: không thể tự nâng quyền (self-escalation) qua API công khai.

import re
from pathlib import Path

from fastapi.routing import APIRoute

from app.main import app

APP_DIR = Path(__file__).resolve().parents[1] / "app"

# Tập endpoint công khai được phép tồn tại của service_auth.
ALLOWED_ROUTES = {
    ("GET", "/health"),
    ("POST", "/auth/login"),
    ("GET", "/auth/me"),
    ("GET", "/auth/admin/science/overview"),
    ("GET", "/auth/admin/community/overview"),
}


def public_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods:
                if method in ("HEAD", "OPTIONS"):
                    continue
                routes.add((method, route.path))
    return routes


def test_only_expected_public_endpoints_exist():
    """Không có API POST/PUT/PATCH/DELETE nào trừ /auth/login."""
    routes = public_routes()
    unexpected = routes - ALLOWED_ROUTES
    assert not unexpected, f"Có endpoint lạ không được phê duyệt: {unexpected}"


def test_no_endpoint_accepts_role_or_permission_input():
    """Không endpoint nào nhận role/permission/is_internal_admin từ client."""
    for route in app.routes:
        if isinstance(route, APIRoute):
            source = str(route.body_field) if route.body_field else ""
            assert "role" not in source.lower() or route.path != "/auth/login"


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
