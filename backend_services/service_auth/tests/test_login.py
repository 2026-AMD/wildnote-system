# tests/test_login.py
# Kiểm thử POST /auth/login với database được mock.

from app.core.rate_limit import login_rate_limiter
from app.core.security import decode_access_token

from .conftest import make_user


def login(client, email: str, password: str):
    return client.post("/auth/login", json={"email": email, "password": password})


# 1. Admin khoa học đăng nhập đúng
def test_science_admin_login_success(client, science_admin):
    resp = login(client, "science@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user_id"] == str(science_admin.id)
    assert body["display_name"] == science_admin.display_name
    assert body["roles"] == ["science_moderator"]
    # Token phải xác minh được và không lộ bí mật
    payload = decode_access_token(body["access_token"])
    assert payload["sub"] == str(science_admin.id)
    assert "password" not in body
    assert "password_hash" not in body


# 2. Admin cộng đồng đăng nhập đúng
def test_community_admin_login_success(client, community_admin):
    resp = login(client, "community@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 200
    body = resp.json()
    assert body["roles"] == ["community_manager"]
    assert body["user_id"] == str(community_admin.id)


# Đăng nhập qua OAuth2 form (Swagger UI của origin/main) vẫn hoạt động
# POST /auth/login nhận cả application/x-www-form-urlencoded
def test_login_with_oauth2_form(client, science_admin):
    resp = client.post(
        "/auth/login",
        data={
            "username": "science@wildnote.test",
            "password": "Correct-Horse-123!",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["roles"] == ["science_moderator"]


def test_login_with_oauth2_form_wrong_password(client, science_admin):
    resp = client.post(
        "/auth/login",
        data={"username": "science@wildnote.test", "password": "sai-mat-khau"},
    )
    assert resp.status_code == 401


# 3. Sai mật khẩu
def test_wrong_password(client, science_admin):
    resp = login(client, "science@wildnote.test", "sai-mat-khau-123")
    assert resp.status_code == 401


# 4. Email không tồn tại
def test_unknown_email(client):
    resp = login(client, "khong-ton-tai@wildnote.test", "bat-ky-mat-khau")
    assert resp.status_code == 401


# 5. Tài khoản chưa kích hoạt
def test_inactive_admin_cannot_login(client, fake_db):
    fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=("science_moderator",),
            is_active=False,
            is_internal_admin=True,
        )
    )
    resp = login(client, "science@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 403


# 13. User thường chưa xác minh email
def test_unverified_regular_user(client, fake_db):
    fake_db.add(
        make_user(
            "user-thuong@wildnote.test",
            roles=("customer",),
            is_verified=False,
        )
    )
    resp = login(client, "user-thuong@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 403
    assert "xác minh" in resp.json()["detail"].lower()


# User thường ĐÃ xác minh email -> đăng nhập được
def test_verified_regular_user_can_login(client, fake_db):
    fake_db.add(
        make_user(
            "user-da-xac-minh@wildnote.test",
            roles=("customer",),
            is_verified=True,
        )
    )
    resp = login(client, "user-da-xac-minh@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 200
    assert resp.json()["roles"] == ["customer"]


# 14. Tài khoản "Admin" nhưng không được cấp phát hợp lệ:
# có role Admin nhưng is_internal_admin=false và email chưa xác minh
def test_admin_role_without_internal_flag_unverified(client, fake_db):
    fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=("science_moderator",),
            is_verified=False,
            is_internal_admin=False,
        )
    )
    resp = login(client, "science@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 403
    assert "xác minh" in resp.json()["detail"].lower()


# 14b. Admin nội bộ đã bị thu hồi toàn bộ role -> không còn vai trò hợp lệ
def test_internal_admin_without_roles(client, fake_db):
    fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=(),
            is_internal_admin=True,
        )
    )
    resp = login(client, "science@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 403
    assert "vai trò" in resp.json()["detail"].lower()


# Tài khoản không có mật khẩu (chưa cấp phát) không thể đăng nhập
def test_account_without_password(client, fake_db):
    fake_db.add(
        make_user(
            "science@wildnote.test",
            password=None,
            roles=("science_moderator",),
            is_internal_admin=True,
        )
    )
    resp = login(client, "science@wildnote.test", "bat-ky-mat-khau")
    assert resp.status_code == 401


# Rate limit: đăng nhập sai liên tiếp bị chặn (429)
def test_rate_limit_after_repeated_failures(client, fake_db):
    fake_db.add(
        make_user("science@wildnote.test", roles=("science_moderator",),
                  is_internal_admin=True)
    )
    for _ in range(login_rate_limiter.max_failures):
        resp = login(client, "science@wildnote.test", "sai-mat-khau")
        assert resp.status_code == 401
    resp = login(client, "science@wildnote.test", "Correct-Horse-123!")
    assert resp.status_code == 429
