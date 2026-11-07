"""Admin user-management tests (super-admin gate + camelCase payloads)."""
import uuid

import pytest
from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models_user import Role, User, UserRole
from tests.helpers import login, register_and_verify, unique_email


def _grant_role(email: str, code: str) -> None:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        role = db.scalar(select(Role).where(Role.code == code))
        assert user and role
        existing = db.scalar(
            select(UserRole).where(
                UserRole.user_id == user.id, UserRole.role_id == role.id
            )
        )
        if existing is None:
            db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()


def _admin_client(client, otp_outbox):
    email = unique_email()
    register_and_verify(client, email, "AdminPass1!")
    _grant_role(email, "super_admin")
    session = login(client, email, "AdminPass1!")
    token = session["tokens"]["accessToken"]
    return client, {"Authorization": f"Bearer {token}"}, email


def test_admin_requires_super_admin(client, otp_outbox):
    session = register_and_verify(client)
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}
    response = client.get("/admin/users", headers=headers)
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_admin_list_users(client, otp_outbox):
    _, headers, _ = _admin_client(client, otp_outbox)
    response = client.get("/admin/users", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert {"items", "offset", "limit"} <= set(body)
    assert body["items"], "expected at least the admin user in the list"
    item = body["items"][0]
    assert {
        "id", "email", "displayName", "role", "emailVerified", "avatarUrl", "isActive"
    } <= set(item)


def test_admin_update_user(client, otp_outbox):
    _, headers, _ = _admin_client(client, otp_outbox)

    target_email = unique_email()
    register_and_verify(client, target_email)

    with SessionLocal() as db:
        target = db.scalar(select(User).where(User.email == target_email))

    response = client.patch(
        f"/admin/users/{target.id}",
        headers=headers,
        json={"displayName": "Renamed User"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["displayName"] == "Renamed User"
    assert body["emailVerified"] is True

    # Status changes must use the dedicated endpoints so sessions are revoked.
    rejected = client.patch(
        f"/admin/users/{target.id}",
        headers=headers,
        json={"isActive": False},
    )
    assert rejected.status_code == 422


def test_admin_cannot_deactivate_self(client, otp_outbox):
    _, headers, admin_email = _admin_client(client, otp_outbox)
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.email == admin_email))

    response = client.post(f"/admin/users/{admin.id}/deactivate", headers=headers)
    assert response.status_code == 400


def test_deactivate_blocks_login_and_revokes_sessions(client, otp_outbox):
    _, headers, _ = _admin_client(client, otp_outbox)

    target_email = unique_email()
    session = register_and_verify(client, target_email)
    refresh_token = session["tokens"]["refreshToken"]
    access_token = session["tokens"]["accessToken"]

    with SessionLocal() as db:
        target = db.scalar(select(User).where(User.email == target_email))

    response = client.post(f"/admin/users/{target.id}/deactivate", headers=headers)
    assert response.status_code == 200

    # Active sessions die immediately.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 400
    assert response.json()["code"] == "REFRESH_INVALID"

    # Login is blocked too.
    response = client.post(
        "/auth/login", json={"email": target_email, "password": "Password1!"}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_DISABLED"

    # Reactivate → login works again.
    response = client.post(f"/admin/users/{target.id}/activate", headers=headers)
    assert response.status_code == 200
    # Reactivation never revives an access token minted before deactivation.
    response = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 401
    response = client.post(
        "/auth/login", json={"email": target_email, "password": "Password1!"}
    )
    assert response.status_code == 200


def _create_provisioned_admin(client, headers, role="science_moderator", **overrides):
    body = {
        "username": "mod_" + uuid.uuid4().hex[:10],
        "email": unique_email(),
        "displayName": "Provisioned Admin",
        "password": "AdminPass123!",
        "roleCode": role,
        **overrides,
    }
    response = client.post("/admin/users", headers=headers, json=body)
    return body, response


@pytest.mark.parametrize("role", ["science_moderator", "community_manager"])
def test_provisioned_admin_logs_in_by_username_without_email_otp(client, otp_outbox, role):
    _, headers, _ = _admin_client(client, otp_outbox)
    sent_before = len(otp_outbox)
    body, created = _create_provisioned_admin(client, headers, role)
    assert created.status_code == 201, created.text
    assert created.json()["username"] == body["username"]
    response = client.post('/admin/auth/login', json={"username": body['username'].upper(), "password": body['password']})
    assert response.status_code == 200, response.text
    assert response.json()['user']['emailVerified'] is False
    assert response.json()['user']['role'] == {"science_moderator": "SCIENCE_MOD", "community_manager": "COMMUNITY_MGR"}[role]
    assert len(otp_outbox) == sent_before
    assert client.post('/auth/login', json={"email": body['email'], "password": body['password']}).status_code == 401
    assert client.post('/admin/auth/login', json={"email": body['email'], "password": body['password']}).status_code == 422
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": "Incorrect123"}).status_code == 401


def test_admin_username_validation_and_duplicates(client, otp_outbox):
    _, headers, _ = _admin_client(client, otp_outbox)
    body, created = _create_provisioned_admin(client, headers, username="Mixed_" + uuid.uuid4().hex[:8])
    assert created.status_code == 201
    assert created.json()['username'] == body['username'].lower()
    _, duplicate = _create_provisioned_admin(client, headers, username=body['username'].upper())
    assert duplicate.status_code == 409
    _, duplicate_email = _create_provisioned_admin(client, headers, email=body['email'].upper())
    assert duplicate_email.status_code == 409
    for invalid in ['ab', 'email@example.com', '-starts-with-dash', 'with space', 'a'*51]:
        _, response = _create_provisioned_admin(client, headers, username=invalid)
        assert response.status_code == 422
    _, response = _create_provisioned_admin(client, headers, displayName='   ')
    assert response.status_code == 422
    _, response = _create_provisioned_admin(client, headers, role='super_admin')
    assert response.status_code == 422


def test_only_super_admin_can_provision_and_disabled_admin_cannot_login(client, otp_outbox):
    _, headers, _ = _admin_client(client, otp_outbox)
    body, created = _create_provisioned_admin(client, headers)
    assert created.status_code == 201
    session = client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).json()
    mod_headers = {"Authorization": "Bearer " + session['tokens']['accessToken']}
    _, denied = _create_provisioned_admin(client, mod_headers)
    assert denied.status_code == 403
    assert client.post('/admin/users/'+created.json()['userId']+'/deactivate', headers=headers).status_code == 200
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).status_code == 403
    customer = register_and_verify(client)
    _, denied = _create_provisioned_admin(client, {"Authorization": "Bearer " + customer['tokens']['accessToken']})
    assert denied.status_code == 403


def test_admin_password_recovery_uses_email_otp_and_revokes_old_session(client, otp_outbox):
    from tests.helpers import read_last_otp

    _, headers, _ = _admin_client(client, otp_outbox)
    body, created = _create_provisioned_admin(client, headers)
    assert created.status_code == 201
    session = client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).json()
    assert client.post('/auth/forgot-password', json={"email": body['email']}).status_code == 200
    assert otp_outbox[-1].to == body['email']
    assert otp_outbox[-1].purpose == 'reset'
    code = read_last_otp()
    verify = client.post('/auth/verify-otp', json={"email": body['email'], "otp": code, "purpose": "reset"})
    assert verify.status_code == 200
    token = verify.json()['resetToken']
    assert client.post('/auth/reset-password', json={"resetToken": "invalid", "newPassword": "NewAdmin123!"}).status_code == 400
    assert client.post('/auth/reset-password', json={"resetToken": token, "newPassword": "NewAdmin123!"}).status_code == 200
    assert client.post('/auth/reset-password', json={"resetToken": token, "newPassword": "Again123!"}).status_code == 400
    assert client.post('/auth/refresh', json={"refreshToken": session['tokens']['refreshToken']}).status_code == 400
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).status_code == 401
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": "NewAdmin123!"}).status_code == 200


def test_super_admin_cannot_demote_self(client, otp_outbox):
    _, headers, email = _admin_client(client, otp_outbox)
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.email == email))
        uid = admin.id
    assert client.put('/admin/users/'+uid+'/role', headers=headers, json={"roleCode": "customer"}).status_code == 403
