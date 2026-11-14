"""Admin user-management tests (super-admin gate + camelCase payloads)."""
# Nạp thành phần cần dùng: uuid.
import uuid

# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: select.
from sqlalchemy import select

# Nạp thành phần cần dùng: SessionLocal.
from app.db.database import SessionLocal
# Nạp thành phần cần dùng: Role, User, UserRole.
from app.db.models_user import Role, User, UserRole
# Nạp thành phần cần dùng: login, register_and_verify, unique_email.
from tests.helpers import login, register_and_verify, unique_email


# Định nghĩa hàm _grant_role và các bước xử lý của hàm.
def _grant_role(email: str, code: str) -> None:
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho user.
        user = db.scalar(select(User).where(User.email == email))
        # Gán giá trị cho role.
        role = db.scalar(select(Role).where(Role.code == code))
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert user and role
        # Gán giá trị cho existing.
        existing = db.scalar(
            select(UserRole).where(
                UserRole.user_id == user.id, UserRole.role_id == role.id
            )
        )
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if existing is None:
            # Gọi db.add để thực hiện bước xử lý.
            db.add(UserRole(user_id=user.id, role_id=role.id))
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()


# Định nghĩa hàm _admin_client và các bước xử lý của hàm.
def _admin_client(client, otp_outbox):
    # Gán giá trị cho email.
    email = unique_email()
    # Gọi register_and_verify để thực hiện bước xử lý.
    register_and_verify(client, email, "AdminPass1!")
    # Gọi _grant_role để thực hiện bước xử lý.
    _grant_role(email, "super_admin")
    # Gán giá trị cho session.
    session = login(client, email, "AdminPass1!")
    # Gán giá trị cho token.
    token = session["tokens"]["accessToken"]
    # Trả kết quả cho nơi gọi hàm.
    return client, {"Authorization": f"Bearer {token}"}, email


# Định nghĩa hàm test_admin_requires_super_admin và các bước xử lý của hàm.
def test_admin_requires_super_admin(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho headers.
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}
    # Gán giá trị cho response.
    response = client.get("/admin/users", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "FORBIDDEN"


# Định nghĩa hàm test_admin_list_users và các bước xử lý của hàm.
def test_admin_list_users(client, otp_outbox):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)
    # Gán giá trị cho response.
    response = client.get("/admin/users", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho body.
    body = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert {"items", "offset", "limit"} <= set(body)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["items"], "expected at least the admin user in the list"
    # Gán giá trị cho item.
    item = body["items"][0]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert {
        "id", "email", "displayName", "role", "emailVerified", "avatarUrl", "isActive"
    } <= set(item)


# Định nghĩa hàm test_admin_update_user và các bước xử lý của hàm.
def test_admin_update_user(client, otp_outbox):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)

    # Gán giá trị cho target_email.
    target_email = unique_email()
    # Gọi register_and_verify để thực hiện bước xử lý.
    register_and_verify(client, target_email)

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho target.
        target = db.scalar(select(User).where(User.email == target_email))

    # Gán giá trị cho response.
    response = client.patch(
        f"/admin/users/{target.id}",
        headers=headers,
        json={"displayName": "Renamed User"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho body.
    body = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["displayName"] == "Renamed User"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["emailVerified"] is True

    # Status changes must use the dedicated endpoints so sessions are revoked.
    rejected = client.patch(
        f"/admin/users/{target.id}",
        headers=headers,
        json={"isActive": False},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert rejected.status_code == 422


# Định nghĩa hàm test_admin_cannot_deactivate_self và các bước xử lý của hàm.
def test_admin_cannot_deactivate_self(client, otp_outbox):
    # Gán giá trị cho (_, headers, admin_email).
    _, headers, admin_email = _admin_client(client, otp_outbox)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho admin.
        admin = db.scalar(select(User).where(User.email == admin_email))

    # Gán giá trị cho response.
    response = client.post(f"/admin/users/{admin.id}/deactivate", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400


# Định nghĩa hàm test_deactivate_blocks_login_and_revokes_sessions và các bước xử lý của hàm.
def test_deactivate_blocks_login_and_revokes_sessions(client, otp_outbox):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)

    # Gán giá trị cho target_email.
    target_email = unique_email()
    # Gán giá trị cho session.
    session = register_and_verify(client, target_email)
    # Gán giá trị cho refresh_token.
    refresh_token = session["tokens"]["refreshToken"]
    # Gán giá trị cho access_token.
    access_token = session["tokens"]["accessToken"]

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho target.
        target = db.scalar(select(User).where(User.email == target_email))

    # Gán giá trị cho response.
    response = client.post(f"/admin/users/{target.id}/deactivate", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200

    # Active sessions die immediately.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "REFRESH_INVALID"

    # Login is blocked too.
    response = client.post(
        "/auth/login", json={"email": target_email, "password": "Password1!"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "ACCOUNT_DISABLED"

    # Reactivate → login works again.
    response = client.post(f"/admin/users/{target.id}/activate", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Reactivation never revives an access token minted before deactivation.
    response = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Gán giá trị cho response.
    response = client.post(
        "/auth/login", json={"email": target_email, "password": "Password1!"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# Định nghĩa hàm _create_provisioned_admin và các bước xử lý của hàm.
def _create_provisioned_admin(client, headers, role="science_moderator", **overrides):
    # Gán giá trị cho body.
    body = {
        "username": "mod_" + uuid.uuid4().hex[:10],
        "email": unique_email(),
        "displayName": "Provisioned Admin",
        "password": "AdminPass123!",
        "roleCode": role,
        **overrides,
    }
    # Gán giá trị cho response.
    response = client.post("/admin/users", headers=headers, json=body)
    # Trả kết quả cho nơi gọi hàm.
    return body, response


@pytest.mark.parametrize("role", ["science_moderator", "community_manager"])
def test_provisioned_admin_logs_in_by_username_without_email_otp(client, otp_outbox, role):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)
    # Gán giá trị cho sent_before.
    sent_before = len(otp_outbox)
    # Gán giá trị cho (body, created).
    body, created = _create_provisioned_admin(client, headers, role)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.status_code == 201, created.text
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.json()["username"] == body["username"]
    # Gán giá trị cho response.
    response = client.post('/admin/auth/login', json={"username": body['username'].upper(), "password": body['password']})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200, response.text
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()['user']['emailVerified'] is False
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()['user']['role'] == {"science_moderator": "SCIENCE_MOD", "community_manager": "COMMUNITY_MGR"}[role]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert len(otp_outbox) == sent_before
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/login', json={"email": body['email'], "password": body['password']}).status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/auth/login', json={"email": body['email'], "password": body['password']}).status_code == 422
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": "Incorrect123"}).status_code == 401


# Định nghĩa hàm test_admin_username_validation_and_duplicates và các bước xử lý của hàm.
def test_admin_username_validation_and_duplicates(client, otp_outbox):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)
    # Gán giá trị cho (body, created).
    body, created = _create_provisioned_admin(client, headers, username="Mixed_" + uuid.uuid4().hex[:8])
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.status_code == 201
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.json()['username'] == body['username'].lower()
    # Gán giá trị cho (_, duplicate).
    _, duplicate = _create_provisioned_admin(client, headers, username=body['username'].upper())
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert duplicate.status_code == 409
    # Gán giá trị cho (_, duplicate_email).
    _, duplicate_email = _create_provisioned_admin(client, headers, email=body['email'].upper())
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert duplicate_email.status_code == 409
    # Duyệt lần lượt các phần tử qua invalid.
    for invalid in ['ab', 'email@example.com', '-starts-with-dash', 'with space', 'a'*51]:
        # Gán giá trị cho (_, response).
        _, response = _create_provisioned_admin(client, headers, username=invalid)
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert response.status_code == 422
    # Gán giá trị cho (_, response).
    _, response = _create_provisioned_admin(client, headers, displayName='   ')
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 422
    # Gán giá trị cho (_, response).
    _, response = _create_provisioned_admin(client, headers, role='super_admin')
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 422


# Định nghĩa hàm test_only_super_admin_can_provision_and_disabled_admin_cannot_login và các bước xử lý của hàm.
def test_only_super_admin_can_provision_and_disabled_admin_cannot_login(client, otp_outbox):
    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)
    # Gán giá trị cho (body, created).
    body, created = _create_provisioned_admin(client, headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.status_code == 201
    # Gán giá trị cho session.
    session = client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).json()
    # Gán giá trị cho mod_headers.
    mod_headers = {"Authorization": "Bearer " + session['tokens']['accessToken']}
    # Gán giá trị cho (_, denied).
    _, denied = _create_provisioned_admin(client, mod_headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert denied.status_code == 403
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/users/'+created.json()['userId']+'/deactivate', headers=headers).status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).status_code == 403
    # Gán giá trị cho customer.
    customer = register_and_verify(client)
    # Gán giá trị cho (_, denied).
    _, denied = _create_provisioned_admin(client, {"Authorization": "Bearer " + customer['tokens']['accessToken']})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert denied.status_code == 403


# Định nghĩa hàm test_admin_password_recovery_uses_email_otp_and_revokes_old_session và các bước xử lý của hàm.
def test_admin_password_recovery_uses_email_otp_and_revokes_old_session(client, otp_outbox):
    # Nạp thành phần cần dùng: read_last_otp.
    from tests.helpers import read_last_otp

    # Gán giá trị cho (_, headers, _).
    _, headers, _ = _admin_client(client, otp_outbox)
    # Gán giá trị cho (body, created).
    body, created = _create_provisioned_admin(client, headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert created.status_code == 201
    # Gán giá trị cho session.
    session = client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/forgot-password', json={"email": body['email']}).status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].to == body['email']
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].purpose == 'reset'
    # Gán giá trị cho code.
    code = read_last_otp()
    # Gán giá trị cho verify.
    verify = client.post('/auth/verify-otp', json={"email": body['email'], "otp": code, "purpose": "reset"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert verify.status_code == 200
    # Gán giá trị cho token.
    token = verify.json()['resetToken']
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/reset-password', json={"resetToken": "invalid", "newPassword": "NewAdmin123!"}).status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/reset-password', json={"resetToken": token, "newPassword": "NewAdmin123!"}).status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/reset-password', json={"resetToken": token, "newPassword": "Again123!"}).status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/auth/refresh', json={"refreshToken": session['tokens']['refreshToken']}).status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": body['password']}).status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post('/admin/auth/login', json={"username": body['username'], "password": "NewAdmin123!"}).status_code == 200


# Định nghĩa hàm test_super_admin_cannot_demote_self và các bước xử lý của hàm.
def test_super_admin_cannot_demote_self(client, otp_outbox):
    # Gán giá trị cho (_, headers, email).
    _, headers, email = _admin_client(client, otp_outbox)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho admin.
        admin = db.scalar(select(User).where(User.email == email))
        # Gán giá trị cho uid.
        uid = admin.id
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.put('/admin/users/'+uid+'/role', headers=headers, json={"roleCode": "customer"}).status_code == 403
