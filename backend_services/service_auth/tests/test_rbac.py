# tests/test_rbac.py
# Kiểm thử phân quyền RBAC backend (cases 10, 11, 12, 15).

from app.core.security import create_access_token

from .conftest import make_user

SCIENCE_ENDPOINT = "/auth/admin/science/overview"
COMMUNITY_ENDPOINT = "/auth/admin/community/overview"


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# science_admin gọi API thuộc quyền khoa học -> 200
def test_science_admin_can_access_science(client, science_admin):
    token = create_access_token(science_admin.id)
    resp = client.get(SCIENCE_ENDPOINT, headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["scope"] == "science"


# community_admin gọi API thuộc quyền cộng đồng -> 200
def test_community_admin_can_access_community(client, community_admin):
    token = create_access_token(community_admin.id)
    resp = client.get(COMMUNITY_ENDPOINT, headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["scope"] == "community"


# 10. Admin khoa học gọi API thuộc quyền cộng đồng -> 403
def test_science_admin_cannot_access_community(client, science_admin):
    token = create_access_token(science_admin.id)
    resp = client.get(COMMUNITY_ENDPOINT, headers=auth_header(token))
    assert resp.status_code == 403


# 11. Admin cộng đồng gọi API thuộc quyền khoa học -> 403
def test_community_admin_cannot_access_science(client, community_admin):
    token = create_access_token(community_admin.id)
    resp = client.get(SCIENCE_ENDPOINT, headers=auth_header(token))
    assert resp.status_code == 403


# 12. User thường (customer, đã xác minh) gọi API Admin -> 403
def test_regular_user_cannot_access_admin_apis(client, fake_db):
    user = fake_db.add(
        make_user(
            "user-thuong@wildnote.test",
            roles=("customer",),
            is_verified=True,
        )
    )
    token = create_access_token(user.id)
    assert client.get(SCIENCE_ENDPOINT, headers=auth_header(token)).status_code == 403
    assert client.get(COMMUNITY_ENDPOINT, headers=auth_header(token)).status_code == 403


# 15. Admin bị thu hồi role nhưng token còn hạn -> 403 trên API Admin
def test_revoked_admin_loses_api_access(client, fake_db):
    user = fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=(),
            is_internal_admin=True,
        )
    )
    token = create_access_token(user.id)
    assert client.get(SCIENCE_ENDPOINT, headers=auth_header(token)).status_code == 403
    assert client.get(COMMUNITY_ENDPOINT, headers=auth_header(token)).status_code == 403


# API Admin không có token -> 401 (không phải 403)
def test_admin_apis_without_token(client):
    assert client.get(SCIENCE_ENDPOINT).status_code == 401
    assert client.get(COMMUNITY_ENDPOINT).status_code == 401


#science_admin gọi API cộng đồng bị chặn dù token mới tinh,
# chứng minh quyền đến từ database chứ không phải token cũ.
def test_permissions_always_read_from_database(client, fake_db):
    user = fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=("science_moderator",),
            permissions={"biodiversity.observations.review"},
            is_internal_admin=True,
        )
    )
    token = create_access_token(user.id)
    # Vẫn 200 khi quyền đúng
    assert client.get(SCIENCE_ENDPOINT, headers=auth_header(token)).status_code == 200
    # Thu hồi quyền trong DB -> 403 ngay, không cần token mới
    fake_db.permissions_by_user[user.id] = set()
    assert client.get(SCIENCE_ENDPOINT, headers=auth_header(token)).status_code == 403
