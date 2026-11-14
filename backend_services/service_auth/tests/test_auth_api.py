"""Endpoint contract tests for the auth flows used by the mobile app."""
# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone

# Nạp thành phần cần dùng: SessionLocal.
from app.db.database import SessionLocal
# Nạp thành phần cần dùng: User.
from app.db.models_user import User
# Nạp thành phần cần dùng: OtpCode.
from app.models_auth import OtpCode
# Nạp thành phần cần dùng: auth.
from app.routes import auth as auth_routes
# Nạp thành phần cần dùng: backdate_user, login, read_last_otp.
from tests.helpers import (
    backdate_user,
    login,
    read_last_otp,
    register_and_verify,
    register_user,
    unique_email,
)


# ---------- Health & shape ----------

# Định nghĩa hàm test_health và các bước xử lý của hàm.
def test_health(client):
    # Gán giá trị cho response.
    response = client.get("/health")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json() == {"status": "ok"}


# Định nghĩa hàm test_validation_error_shape và các bước xử lý của hàm.
def test_validation_error_shape(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "x", "displayName": ""},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 422
    # Gán giá trị cho body.
    body = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["code"] == "VALIDATION_ERROR"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["message"]


# ---------- Register ----------

# Định nghĩa hàm test_register_returns_user_id và các bước xử lý của hàm.
def test_register_returns_user_id(client, otp_outbox):
    # Gán giá trị cho email.
    email = unique_email()
    # Gán giá trị cho response.
    response = client.post(
        "/auth/register",
        json={"email": email, "password": "Password1!", "displayName": "Ada Lovelace"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 201
    # Gán giá trị cho body.
    body = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert set(body) == {"userId"}
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].to == email
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].purpose == "signup"


# Định nghĩa hàm test_register_email_is_normalized và các bước xử lý của hàm.
def test_register_email_is_normalized(client, otp_outbox):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/register",
        json={
            "email": "  MixedCase@Wildnote.APP ",
            "password": "Password1!",
            "displayName": "Normalize",
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 201
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho stored.
        stored = db.query(User).filter(User.email == "mixedcase@wildnote.app").first()
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert stored is not None


# Định nghĩa hàm test_register_duplicate_email và các bước xử lý của hàm.
def test_register_duplicate_email(client, otp_outbox):
    # Gán giá trị cho (email, password).
    email, password = register_user(client)
    # Gán giá trị cho response.
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "displayName": "Dup"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 409
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "EMAIL_TAKEN"


# Định nghĩa hàm test_register_rejects_weak_password và các bước xử lý của hàm.
def test_register_rejects_weak_password(client, otp_outbox):
    # Duyệt lần lượt các phần tử qua weak.
    for weak in ("short1", "alllettersonly", "12345678"):
        # Gán giá trị cho response.
        response = client.post(
            "/auth/register",
            json={"email": unique_email(), "password": weak, "displayName": "Weak"},
        )
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert response.status_code == 422, weak
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert response.json()["code"] == "PASSWORD_TOO_WEAK"


# ---------- Login ----------

# Định nghĩa hàm test_login_shape_and_ttls và các bước xử lý của hàm.
def test_login_shape_and_ttls(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert set(session) == {"user", "tokens"}
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert set(session["user"]) == {
        "id", "email", "displayName", "role", "emailVerified", "avatarUrl",
        "phone", "location",
    }
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert session["user"]["role"] == "CITIZEN"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert session["user"]["emailVerified"] is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert set(session["tokens"]) == {"accessToken", "refreshToken", "expiresIn"}
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert session["tokens"]["expiresIn"] == 30 * 60


# Định nghĩa hàm test_login_requires_verified_email và các bước xử lý của hàm.
def test_login_requires_verified_email(client, otp_outbox):
    # Gán giá trị cho (email, password).
    email, password = register_user(client)
    # Gán giá trị cho response.
    response = client.post("/auth/login", json={"email": email, "password": password})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "EMAIL_NOT_VERIFIED"


# Định nghĩa hàm test_login_wrong_password và các bước xử lý của hàm.
def test_login_wrong_password(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho email.
    email = session["user"]["email"]
    # Gán giá trị cho response.
    response = client.post("/auth/login", json={"email": email, "password": "Wrong123!"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "INVALID_CREDENTIALS"


# Định nghĩa hàm test_login_unknown_email và các bước xử lý của hàm.
def test_login_unknown_email(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/login", json={"email": unique_email(), "password": "Password1!"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "INVALID_CREDENTIALS"


# ---------- OTP verification ----------

# Định nghĩa hàm test_verify_signup_wrong_code_then_lockout và các bước xử lý của hàm.
def test_verify_signup_wrong_code_then_lockout(client, otp_outbox):
    # Gán giá trị cho (email, _).
    email, _ = register_user(client)
    # Gán giá trị cho wrong.
    wrong = "000000"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].code != wrong

    # Duyệt lần lượt các phần tử qua _.
    for _ in range(3):
        # Gán giá trị cho response.
        response = client.post(
            "/auth/verify-otp",
            json={"email": email, "otp": wrong, "purpose": "signup"},
        )
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert response.status_code == 400
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert response.json()["code"] == "OTP_INVALID"

    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": wrong, "purpose": "signup"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 429
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "TOO_MANY_ATTEMPTS"


# Định nghĩa hàm test_verify_signup_expired_code và các bước xử lý của hàm.
def test_verify_signup_expired_code(client, otp_outbox):
    # Gán giá trị cho (email, _).
    email, _ = register_user(client)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho record.
        record = db.get(OtpCode, {"email": email, "purpose": "signup"})
        # Gán giá trị cho record.expires_at.
        record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()

    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "signup"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "OTP_EXPIRED"


# Định nghĩa hàm test_verify_signup_success_is_single_use và các bước xử lý của hàm.
def test_verify_signup_success_is_single_use(client, otp_outbox):
    # Gán giá trị cho (email, _).
    email, _ = register_user(client)
    # Gán giá trị cho code.
    code = read_last_otp()

    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": code, "purpose": "signup"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["kind"] == "session"

    # The same code cannot be replayed.
    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": code, "purpose": "signup"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "OTP_INVALID"


# Định nghĩa hàm test_resend_cooldown_and_fresh_code và các bước xử lý của hàm.
def test_resend_cooldown_and_fresh_code(client, otp_outbox):
    # Gán giá trị cho (email, _).
    email, _ = register_user(client)

    # Gán giá trị cho response.
    response = client.post("/auth/resend-otp", json={"email": email, "purpose": "signup"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 429
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "RESEND_TOO_FAST"

    # Simulate the cooldown window passing.
    with SessionLocal() as db:
        # Gán giá trị cho record.
        record = db.get(OtpCode, {"email": email, "purpose": "signup"})
        # Gán giá trị cho record.last_sent_at.
        record.last_sent_at = datetime.now(timezone.utc) - timedelta(seconds=120)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()

    # Gán giá trị cho previous_code.
    previous_code = read_last_otp()
    # Gán giá trị cho response.
    response = client.post("/auth/resend-otp", json={"email": email, "purpose": "signup"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho new_code.
    new_code = read_last_otp()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert new_code != previous_code

    # The freshly issued code verifies.
    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": new_code, "purpose": "signup"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["kind"] == "session"


# Định nghĩa hàm test_resend_signup_unknown_email_is_404 và các bước xử lý của hàm.
def test_resend_signup_unknown_email_is_404(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/resend-otp", json={"email": unique_email(), "purpose": "signup"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 404
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "UNKNOWN"


# Định nghĩa hàm test_resend_reset_unknown_email_is_silent và các bước xử lý của hàm.
def test_resend_reset_unknown_email_is_silent(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/resend-otp", json={"email": unique_email(), "purpose": "reset"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# ---------- Forgot / reset password ----------

# Định nghĩa hàm test_forgot_password_unknown_email_is_silent và các bước xử lý của hàm.
def test_forgot_password_unknown_email_is_silent(client):
    # Gán giá trị cho response.
    response = client.post("/auth/forgot-password", json={"email": unique_email()})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# Định nghĩa hàm test_full_reset_flow_revokes_sessions và các bước xử lý của hàm.
def test_full_reset_flow_revokes_sessions(client, otp_outbox):
    # Gán giá trị cho (email, old_password).
    email, old_password = "reset-flow@wildnote.app", "OldPass123"
    # Gán giá trị cho session.
    session = register_and_verify(client, email, old_password)
    # Gán giá trị cho old_refresh.
    old_refresh = session["tokens"]["refreshToken"]
    # Gán giá trị cho old_access.
    old_access = session["tokens"]["accessToken"]

    # Gán giá trị cho response.
    response = client.post("/auth/forgot-password", json={"email": email})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].purpose == "reset"

    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "reset"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho data.
    data = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert data["kind"] == "reset"
    # Gán giá trị cho reset_token.
    reset_token = data["resetToken"]

    # Gán giá trị cho response.
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": reset_token, "newPassword": "NewPass456"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200

    # Old password dead, new password alive.
    assert (
        client.post("/auth/login", json={"email": email, "password": old_password})
        .status_code
        == 401
    )
    # Gán giá trị cho tokens.
    tokens = login(client, email, "NewPass456")["tokens"]

    # The pre-reset refresh token was revoked; the reset token is single-use.
    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "REFRESH_INVALID"
    # Gán giá trị cho response.
    response = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {old_access}"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Gán giá trị cho response.
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": reset_token, "newPassword": "Another789"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "RESET_TOKEN_INVALID"

    # And the freshly issued session still works.
    response = client.post("/auth/refresh", json={"refreshToken": tokens["refreshToken"]})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# Định nghĩa hàm test_reset_password_rejects_weak_password và các bước xử lý của hàm.
def test_reset_password_rejects_weak_password(client, otp_outbox):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": "whatever", "newPassword": "weak"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 422
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "PASSWORD_TOO_WEAK"


# Định nghĩa hàm test_reset_password_invalid_token và các bước xử lý của hàm.
def test_reset_password_invalid_token(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": "invalid-token", "newPassword": "NewPass456"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "RESET_TOKEN_INVALID"


# ---------- Refresh / logout ----------

# Định nghĩa hàm test_refresh_rotates_and_detects_reuse và các bước xử lý của hàm.
def test_refresh_rotates_and_detects_reuse(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho old_refresh.
    old_refresh = session["tokens"]["refreshToken"]

    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho rotated.
    rotated = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert set(rotated) == {"accessToken", "refreshToken", "expiresIn"}
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert rotated["refreshToken"] != old_refresh

    # Replaying the retired token triggers reuse detection → family revoked.
    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "REFRESH_INVALID"
    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": rotated["refreshToken"]})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400


# Định nghĩa hàm test_refresh_unknown_token và các bước xử lý của hàm.
def test_refresh_unknown_token(client):
    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": "nope"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "REFRESH_INVALID"


# Định nghĩa hàm test_logout_is_idempotent_and_revokes và các bước xử lý của hàm.
def test_logout_is_idempotent_and_revokes(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho refresh_token.
    refresh_token = session["tokens"]["refreshToken"]
    # Gọi backdate_user để thực hiện bước xử lý.
    backdate_user(session["user"]["email"], days=30)

    # Gán giá trị cho response.
    response = client.post("/auth/logout", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400

    # Gán giá trị cho response.
    response = client.post("/auth/logout", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# Định nghĩa hàm test_logout_blocked_for_new_accounts_on_web và các bước xử lý của hàm.
def test_logout_blocked_for_new_accounts_on_web(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho refresh_token.
    refresh_token = session["tokens"]["refreshToken"]

    # Web + account minutes old → sign-out rejected with the documented code.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "web"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 403
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "SIGN_OUT_RESTRICTED"

    # The rejected attempt did NOT revoke anything — session still live.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# Định nghĩa hàm test_logout_allowed_for_new_accounts_on_mobile và các bước xử lý của hàm.
def test_logout_allowed_for_new_accounts_on_mobile(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho refresh_token.
    refresh_token = session["tokens"]["refreshToken"]

    # Mobile ignores the cooldown entirely, even for a brand-new account.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "mobile"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400


# Định nghĩa hàm test_logout_allowed_after_cooldown và các bước xử lý của hàm.
def test_logout_allowed_after_cooldown(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho email.
    email = session["user"]["email"]
    # Gán giá trị cho refresh_token.
    refresh_token = session["tokens"]["refreshToken"]

    # Age the account past the 7-day cooldown.
    backdate_user(email, days=8)

    # Even on web the sign-out now goes through.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "web"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho response.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 400


# Định nghĩa hàm test_logout_does_not_kill_other_sessions và các bước xử lý của hàm.
def test_logout_does_not_kill_other_sessions(client, otp_outbox):
    # Gán giá trị cho first.
    first = register_and_verify(client)
    # Gán giá trị cho email.
    email = first["user"]["email"]
    # Gán giá trị cho second.
    second = login(client, email, "Password1!")
    # Gọi backdate_user để thực hiện bước xử lý.
    backdate_user(email, days=30)

    # Gán giá trị cho response.
    response = client.post(
        "/auth/logout", json={"refreshToken": first["tokens"]["refreshToken"]}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200

    # The sibling session stays alive — a logout is not theft.
    response = client.post(
        "/auth/refresh", json={"refreshToken": second["tokens"]["refreshToken"]}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200


# ---------- /auth/me ----------

# Định nghĩa hàm test_me_returns_camel_case_user và các bước xử lý của hàm.
def test_me_returns_camel_case_user(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho access.
    access = session["tokens"]["accessToken"]

    # Gán giá trị cho response.
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Gán giá trị cho body.
    body = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["id"] == session["user"]["id"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["role"] == "CITIZEN"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert body["emailVerified"] is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "password_hash" not in body


# Định nghĩa hàm test_profile_update_persists_phone_location_and_validates_name và các bước xử lý của hàm.
def test_profile_update_persists_phone_location_and_validates_name(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho headers.
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}

    # Gán giá trị cho response.
    response = client.patch(
        "/auth/me",
        headers=headers,
        json={
            "displayName": "  Forest Explorer  ",
            "phone": "  +84 901 234 567  ",
            "location": "  Da Nang  ",
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["displayName"] == "Forest Explorer"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["phone"] == "+84 901 234 567"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["location"] == "Da Nang"

    # Gán giá trị cho response.
    response = client.get("/auth/me", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["phone"] == "+84 901 234 567"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["location"] == "Da Nang"

    # Gán giá trị cho response.
    response = client.patch(
        "/auth/me", headers=headers, json={"displayName": "   "}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 422


# Định nghĩa hàm test_email_confirmed_customer_self_delete và các bước xử lý của hàm.
def test_email_confirmed_customer_self_delete(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho email.
    email = session["user"]["email"]
    # Gán giá trị cho access.
    access = session["tokens"]["accessToken"]
    # Gán giá trị cho headers.
    headers = {"Authorization": f"Bearer {access}"}

    # A public resend request cannot send deletion codes for arbitrary users.
    public_resend = client.post(
        "/auth/resend-otp", json={"email": email, "purpose": "delete"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert public_resend.status_code == 403

    # Gán giá trị cho response.
    response = client.post("/auth/me/delete-code", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert otp_outbox[-1].purpose == "delete"

    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": otp_outbox[-1].code, "purpose": "delete"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["kind"] == "delete"
    # Gán giá trị cho deletion_token.
    deletion_token = response.json()["deletionToken"]

    # Gán giá trị cho invalid.
    invalid = client.request(
        "DELETE", "/auth/me", headers=headers, json={"deletionToken": "invalid"}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert invalid.status_code == 400

    # Gán giá trị cho deleted.
    deleted = client.request(
        "DELETE", "/auth/me", headers=headers, json={"deletionToken": deletion_token}
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert deleted.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert deleted.json()["deleted"] is True
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/auth/me", headers=headers).status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post(
        "/auth/login", json={"email": email, "password": "Password1!"}
    ).status_code == 401


# Định nghĩa hàm test_avatar_upload_and_public_fetch và các bước xử lý của hàm.
def test_avatar_upload_and_public_fetch(client, otp_outbox):
    # Nạp thành phần cần dùng: io.
    import io
    # Nạp thành phần cần dùng: Image.
    from PIL import Image

    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho headers.
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}
    # Gán giá trị cho buffer.
    buffer = io.BytesIO()
    # Gọi Image.new('RGB', (32, 24), color=(30, 120, 60)).save để thực hiện bước xử lý.
    Image.new("RGB", (32, 24), color=(30, 120, 60)).save(buffer, format="PNG")
    # Gán giá trị cho image.
    image = buffer.getvalue()

    # Gán giá trị cho upload.
    upload = client.post(
        "/auth/me/avatar",
        headers=headers,
        files={"file": ("profile.png", image, "image/png")},
    )

    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert upload.status_code == 200
    # Gán giá trị cho avatar_url.
    avatar_url = upload.json()["avatarUrl"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert avatar_url.startswith("data:image/jpeg;base64,")
    # Gán giá trị cho profile.
    profile = client.get("/auth/me", headers=headers)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert profile.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert profile.json()["avatarUrl"] == avatar_url



# Định nghĩa hàm test_avatar_upload_requires_authentication và các bước xử lý của hàm.
def test_avatar_upload_requires_authentication(client):
    # Gán giá trị cho response.
    response = client.post(
        "/auth/me/avatar",
        files={"file": ("profile.png", b"\x89PNG\r\n\x1a\nimage", "image/png")},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401


# Định nghĩa hàm test_avatar_upload_rejects_invalid_image_signature và các bước xử lý của hàm.
def test_avatar_upload_rejects_invalid_image_signature(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho response.
    response = client.post(
        "/auth/me/avatar",
        headers={"Authorization": f"Bearer {session['tokens']['accessToken']}"},
        files={"file": ("profile.png", b"not a PNG", "image/png")},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 415


# Định nghĩa hàm test_avatar_upload_rejects_files_over_limit và các bước xử lý của hàm.
def test_avatar_upload_rejects_files_over_limit(client, otp_outbox):
    # Gán giá trị cho session.
    session = register_and_verify(client)
    # Gán giá trị cho response.
    response = client.post(
        "/auth/me/avatar",
        headers={"Authorization": f"Bearer {session['tokens']['accessToken']}"},
        files={
            "file": (
                "profile.png",
                b"\x89PNG\r\n\x1a\n" + b"x" * (auth_routes.MAX_AVATAR_BYTES + 1),
                "image/png",
            )
        },
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 413


# Định nghĩa hàm test_me_without_token_is_401 và các bước xử lý của hàm.
def test_me_without_token_is_401(client):
    # Gán giá trị cho response.
    response = client.get("/auth/me")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "UNAUTHORIZED"


# Định nghĩa hàm test_me_with_garbage_token_is_401 và các bước xử lý của hàm.
def test_me_with_garbage_token_is_401(client):
    # Gán giá trị cho response.
    response = client.get("/auth/me", headers={"Authorization": "Bearer garbage"})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 401
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["code"] == "UNAUTHORIZED"
