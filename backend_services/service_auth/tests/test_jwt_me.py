# tests/test_jwt_me.py
# Kiểm thử xác thực JWT qua GET /auth/me (cases 6-9).

import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.core.security import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
    create_access_token,
)
from app.database import settings

from .conftest import COMMUNITY_PERMISSIONS, SCIENCE_PERMISSIONS, make_user


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# 6. JWT hợp lệ
def test_me_with_valid_jwt(client, science_admin):
    token = create_access_token(science_admin.id)
    resp = client.get("/auth/me", headers=auth_header(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["user_id"] == str(science_admin.id)
    assert body["email"] == "science@wildnote.test"
    assert body["roles"] == ["science_moderator"]
    assert set(body["permissions"]) == SCIENCE_PERMISSIONS
    assert "password_hash" not in body


# 7. JWT hết hạn
def test_me_with_expired_jwt(client, science_admin):
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {
            "sub": str(science_admin.id),
            "type": "access",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=1),
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "jti": str(uuid.uuid4()),
        },
        settings.jwt_secret_key,
        algorithm=JWT_ALGORITHM,
    )
    resp = client.get("/auth/me", headers=auth_header(expired))
    assert resp.status_code == 401


# 8. JWT bị sửa (sai chữ ký)
def test_me_with_tampered_jwt(client, science_admin):
    token = create_access_token(science_admin.id)
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    resp = client.get("/auth/me", headers=auth_header(tampered))
    assert resp.status_code == 401


# 8b. JWT bị sửa payload nhưng ký bằng secret khác
def test_me_with_token_signed_by_attacker(client, science_admin):
    now = datetime.now(timezone.utc)
    forged = jwt.encode(
        {
            "sub": str(science_admin.id),
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=30),
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "jti": str(uuid.uuid4()),
        },
        "secret-attacker-su-dung",
        algorithm=JWT_ALGORITHM,
    )
    resp = client.get("/auth/me", headers=auth_header(forged))
    assert resp.status_code == 401


# 9. Không có JWT
def test_me_without_token(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_me_with_malformed_header(client):
    resp = client.get("/auth/me", headers={"Authorization": "Token xyz"})
    assert resp.status_code == 401


# Token hợp lệ nhưng user đã bị vô hiệu hóa -> 401
def test_me_with_disabled_user(client, fake_db):
    user = fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=("science_moderator",),
            is_active=False,
            is_internal_admin=True,
        )
    )
    token = create_access_token(user.id)
    resp = client.get("/auth/me", headers=auth_header(token))
    assert resp.status_code == 401


# Token hợp lệ nhưng user không còn trong database -> 401
def test_me_with_deleted_user(client):
    ghost_id = uuid.uuid4()
    token = create_access_token(ghost_id)
    resp = client.get("/auth/me", headers=auth_header(token))
    assert resp.status_code == 401


# 15 (phần login/me): Admin bị thu hồi role -> /auth/me phản ánh roles rỗng
def test_me_reflects_revoked_roles(client, fake_db):
    user = fake_db.add(
        make_user(
            "science@wildnote.test",
            roles=(),
            is_internal_admin=True,
        )
    )
    token = create_access_token(user.id)
    resp = client.get("/auth/me", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["roles"] == []
    assert resp.json()["permissions"] == []
