"""Admin user-management tests (super-admin gate + camelCase payloads)."""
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
        json={"displayName": "Renamed User", "isVerified": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["displayName"] == "Renamed User"
    assert body["emailVerified"] is True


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
    response = client.post(
        "/auth/login", json={"email": target_email, "password": "Password1!"}
    )
    assert response.status_code == 200
