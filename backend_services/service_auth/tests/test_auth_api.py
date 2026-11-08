"""Endpoint contract tests for the auth flows used by the mobile app."""
from datetime import datetime, timedelta, timezone

from app.db.database import SessionLocal
from app.db.models_user import User
from app.models_auth import OtpCode
from app.routes import auth as auth_routes
from tests.helpers import (
    backdate_user,
    login,
    read_last_otp,
    register_and_verify,
    register_user,
    unique_email,
)


# ---------- Health & shape ----------

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_validation_error_shape(client):
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "x", "displayName": ""},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"]


# ---------- Register ----------

def test_register_returns_user_id(client, otp_outbox):
    email = unique_email()
    response = client.post(
        "/auth/register",
        json={"email": email, "password": "Password1!", "displayName": "Ada Lovelace"},
    )
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"userId"}
    assert otp_outbox[-1].to == email
    assert otp_outbox[-1].purpose == "signup"


def test_register_email_is_normalized(client, otp_outbox):
    response = client.post(
        "/auth/register",
        json={
            "email": "  MixedCase@Wildnote.APP ",
            "password": "Password1!",
            "displayName": "Normalize",
        },
    )
    assert response.status_code == 201
    with SessionLocal() as db:
        stored = db.query(User).filter(User.email == "mixedcase@wildnote.app").first()
        assert stored is not None


def test_register_duplicate_email(client, otp_outbox):
    email, password = register_user(client)
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "displayName": "Dup"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"


def test_register_rejects_weak_password(client, otp_outbox):
    for weak in ("short1", "alllettersonly", "12345678"):
        response = client.post(
            "/auth/register",
            json={"email": unique_email(), "password": weak, "displayName": "Weak"},
        )
        assert response.status_code == 422, weak
        assert response.json()["code"] == "PASSWORD_TOO_WEAK"


# ---------- Login ----------

def test_login_shape_and_ttls(client, otp_outbox):
    session = register_and_verify(client)
    assert set(session) == {"user", "tokens"}
    assert set(session["user"]) == {
        "id", "email", "displayName", "role", "emailVerified", "avatarUrl",
        "phone", "location",
    }
    assert session["user"]["role"] == "CITIZEN"
    assert session["user"]["emailVerified"] is True
    assert set(session["tokens"]) == {"accessToken", "refreshToken", "expiresIn"}
    assert session["tokens"]["expiresIn"] == 30 * 60


def test_login_requires_verified_email(client, otp_outbox):
    email, password = register_user(client)
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 403
    assert response.json()["code"] == "EMAIL_NOT_VERIFIED"


def test_login_wrong_password(client, otp_outbox):
    session = register_and_verify(client)
    email = session["user"]["email"]
    response = client.post("/auth/login", json={"email": email, "password": "Wrong123!"})
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


def test_login_unknown_email(client):
    response = client.post(
        "/auth/login", json={"email": unique_email(), "password": "Password1!"}
    )
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


# ---------- OTP verification ----------

def test_verify_signup_wrong_code_then_lockout(client, otp_outbox):
    email, _ = register_user(client)
    wrong = "000000"
    assert otp_outbox[-1].code != wrong

    for _ in range(3):
        response = client.post(
            "/auth/verify-otp",
            json={"email": email, "otp": wrong, "purpose": "signup"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "OTP_INVALID"

    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": wrong, "purpose": "signup"},
    )
    assert response.status_code == 429
    assert response.json()["code"] == "TOO_MANY_ATTEMPTS"


def test_verify_signup_expired_code(client, otp_outbox):
    email, _ = register_user(client)
    with SessionLocal() as db:
        record = db.get(OtpCode, {"email": email, "purpose": "signup"})
        record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "signup"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "OTP_EXPIRED"


def test_verify_signup_success_is_single_use(client, otp_outbox):
    email, _ = register_user(client)
    code = read_last_otp()

    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": code, "purpose": "signup"}
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "session"

    # The same code cannot be replayed.
    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": code, "purpose": "signup"}
    )
    assert response.status_code == 400
    assert response.json()["code"] == "OTP_INVALID"


def test_resend_cooldown_and_fresh_code(client, otp_outbox):
    email, _ = register_user(client)

    response = client.post("/auth/resend-otp", json={"email": email, "purpose": "signup"})
    assert response.status_code == 429
    assert response.json()["code"] == "RESEND_TOO_FAST"

    # Simulate the cooldown window passing.
    with SessionLocal() as db:
        record = db.get(OtpCode, {"email": email, "purpose": "signup"})
        record.last_sent_at = datetime.now(timezone.utc) - timedelta(seconds=120)
        db.commit()

    previous_code = read_last_otp()
    response = client.post("/auth/resend-otp", json={"email": email, "purpose": "signup"})
    assert response.status_code == 200
    new_code = read_last_otp()
    assert new_code != previous_code

    # The freshly issued code verifies.
    response = client.post(
        "/auth/verify-otp", json={"email": email, "otp": new_code, "purpose": "signup"}
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "session"


def test_resend_signup_unknown_email_is_404(client):
    response = client.post(
        "/auth/resend-otp", json={"email": unique_email(), "purpose": "signup"}
    )
    assert response.status_code == 404
    assert response.json()["code"] == "UNKNOWN"


def test_resend_reset_unknown_email_is_silent(client):
    response = client.post(
        "/auth/resend-otp", json={"email": unique_email(), "purpose": "reset"}
    )
    assert response.status_code == 200


# ---------- Forgot / reset password ----------

def test_forgot_password_unknown_email_is_silent(client):
    response = client.post("/auth/forgot-password", json={"email": unique_email()})
    assert response.status_code == 200


def test_full_reset_flow_revokes_sessions(client, otp_outbox):
    email, old_password = "reset-flow@wildnote.app", "OldPass123"
    session = register_and_verify(client, email, old_password)
    old_refresh = session["tokens"]["refreshToken"]
    old_access = session["tokens"]["accessToken"]

    response = client.post("/auth/forgot-password", json={"email": email})
    assert response.status_code == 200
    assert otp_outbox[-1].purpose == "reset"

    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "reset"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["kind"] == "reset"
    reset_token = data["resetToken"]

    response = client.post(
        "/auth/reset-password",
        json={"resetToken": reset_token, "newPassword": "NewPass456"},
    )
    assert response.status_code == 200

    # Old password dead, new password alive.
    assert (
        client.post("/auth/login", json={"email": email, "password": old_password})
        .status_code
        == 401
    )
    tokens = login(client, email, "NewPass456")["tokens"]

    # The pre-reset refresh token was revoked; the reset token is single-use.
    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    assert response.status_code == 400
    assert response.json()["code"] == "REFRESH_INVALID"
    response = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {old_access}"}
    )
    assert response.status_code == 401
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": reset_token, "newPassword": "Another789"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "RESET_TOKEN_INVALID"

    # And the freshly issued session still works.
    response = client.post("/auth/refresh", json={"refreshToken": tokens["refreshToken"]})
    assert response.status_code == 200


def test_reset_password_rejects_weak_password(client, otp_outbox):
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": "whatever", "newPassword": "weak"},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "PASSWORD_TOO_WEAK"


def test_reset_password_invalid_token(client):
    response = client.post(
        "/auth/reset-password",
        json={"resetToken": "invalid-token", "newPassword": "NewPass456"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "RESET_TOKEN_INVALID"


# ---------- Refresh / logout ----------

def test_refresh_rotates_and_detects_reuse(client, otp_outbox):
    session = register_and_verify(client)
    old_refresh = session["tokens"]["refreshToken"]

    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    assert response.status_code == 200
    rotated = response.json()
    assert set(rotated) == {"accessToken", "refreshToken", "expiresIn"}
    assert rotated["refreshToken"] != old_refresh

    # Replaying the retired token triggers reuse detection → family revoked.
    response = client.post("/auth/refresh", json={"refreshToken": old_refresh})
    assert response.status_code == 400
    assert response.json()["code"] == "REFRESH_INVALID"
    response = client.post("/auth/refresh", json={"refreshToken": rotated["refreshToken"]})
    assert response.status_code == 400


def test_refresh_unknown_token(client):
    response = client.post("/auth/refresh", json={"refreshToken": "nope"})
    assert response.status_code == 400
    assert response.json()["code"] == "REFRESH_INVALID"


def test_logout_is_idempotent_and_revokes(client, otp_outbox):
    session = register_and_verify(client)
    refresh_token = session["tokens"]["refreshToken"]
    backdate_user(session["user"]["email"], days=30)

    response = client.post("/auth/logout", json={"refreshToken": refresh_token})
    assert response.status_code == 200
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 400

    response = client.post("/auth/logout", json={"refreshToken": refresh_token})
    assert response.status_code == 200


def test_logout_blocked_for_new_accounts_on_web(client, otp_outbox):
    session = register_and_verify(client)
    refresh_token = session["tokens"]["refreshToken"]

    # Web + account minutes old → sign-out rejected with the documented code.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "web"}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "SIGN_OUT_RESTRICTED"

    # The rejected attempt did NOT revoke anything — session still live.
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 200


def test_logout_allowed_for_new_accounts_on_mobile(client, otp_outbox):
    session = register_and_verify(client)
    refresh_token = session["tokens"]["refreshToken"]

    # Mobile ignores the cooldown entirely, even for a brand-new account.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "mobile"}
    )
    assert response.status_code == 200
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 400


def test_logout_allowed_after_cooldown(client, otp_outbox):
    session = register_and_verify(client)
    email = session["user"]["email"]
    refresh_token = session["tokens"]["refreshToken"]

    # Age the account past the 7-day cooldown.
    backdate_user(email, days=8)

    # Even on web the sign-out now goes through.
    response = client.post(
        "/auth/logout", json={"refreshToken": refresh_token, "platform": "web"}
    )
    assert response.status_code == 200
    response = client.post("/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 400


def test_logout_does_not_kill_other_sessions(client, otp_outbox):
    first = register_and_verify(client)
    email = first["user"]["email"]
    second = login(client, email, "Password1!")
    backdate_user(email, days=30)

    response = client.post(
        "/auth/logout", json={"refreshToken": first["tokens"]["refreshToken"]}
    )
    assert response.status_code == 200

    # The sibling session stays alive — a logout is not theft.
    response = client.post(
        "/auth/refresh", json={"refreshToken": second["tokens"]["refreshToken"]}
    )
    assert response.status_code == 200


# ---------- /auth/me ----------

def test_me_returns_camel_case_user(client, otp_outbox):
    session = register_and_verify(client)
    access = session["tokens"]["accessToken"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == session["user"]["id"]
    assert body["role"] == "CITIZEN"
    assert body["emailVerified"] is True
    assert "password_hash" not in body


def test_profile_update_persists_phone_location_and_validates_name(client, otp_outbox):
    session = register_and_verify(client)
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}

    response = client.patch(
        "/auth/me",
        headers=headers,
        json={
            "displayName": "  Forest Explorer  ",
            "phone": "  +84 901 234 567  ",
            "location": "  Da Nang  ",
        },
    )
    assert response.status_code == 200
    assert response.json()["displayName"] == "Forest Explorer"
    assert response.json()["phone"] == "+84 901 234 567"
    assert response.json()["location"] == "Da Nang"

    response = client.get("/auth/me", headers=headers)
    assert response.json()["phone"] == "+84 901 234 567"
    assert response.json()["location"] == "Da Nang"

    response = client.patch(
        "/auth/me", headers=headers, json={"displayName": "   "}
    )
    assert response.status_code == 422


def test_email_confirmed_customer_self_delete(client, otp_outbox):
    session = register_and_verify(client)
    email = session["user"]["email"]
    access = session["tokens"]["accessToken"]
    headers = {"Authorization": f"Bearer {access}"}

    # A public resend request cannot send deletion codes for arbitrary users.
    public_resend = client.post(
        "/auth/resend-otp", json={"email": email, "purpose": "delete"}
    )
    assert public_resend.status_code == 403

    response = client.post("/auth/me/delete-code", headers=headers)
    assert response.status_code == 200
    assert otp_outbox[-1].purpose == "delete"

    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": otp_outbox[-1].code, "purpose": "delete"},
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "delete"
    deletion_token = response.json()["deletionToken"]

    invalid = client.request(
        "DELETE", "/auth/me", headers=headers, json={"deletionToken": "invalid"}
    )
    assert invalid.status_code == 400

    deleted = client.request(
        "DELETE", "/auth/me", headers=headers, json={"deletionToken": deletion_token}
    )
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert client.post(
        "/auth/login", json={"email": email, "password": "Password1!"}
    ).status_code == 401


def test_avatar_upload_and_public_fetch(client, otp_outbox):
    import io
    from PIL import Image

    session = register_and_verify(client)
    headers = {"Authorization": f"Bearer {session['tokens']['accessToken']}"}
    buffer = io.BytesIO()
    Image.new("RGB", (32, 24), color=(30, 120, 60)).save(buffer, format="PNG")
    image = buffer.getvalue()

    upload = client.post(
        "/auth/me/avatar",
        headers=headers,
        files={"file": ("profile.png", image, "image/png")},
    )

    assert upload.status_code == 200
    avatar_url = upload.json()["avatarUrl"]
    assert avatar_url.startswith("data:image/jpeg;base64,")
    profile = client.get("/auth/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["avatarUrl"] == avatar_url



def test_avatar_upload_requires_authentication(client):
    response = client.post(
        "/auth/me/avatar",
        files={"file": ("profile.png", b"\x89PNG\r\n\x1a\nimage", "image/png")},
    )
    assert response.status_code == 401


def test_avatar_upload_rejects_invalid_image_signature(client, otp_outbox):
    session = register_and_verify(client)
    response = client.post(
        "/auth/me/avatar",
        headers={"Authorization": f"Bearer {session['tokens']['accessToken']}"},
        files={"file": ("profile.png", b"not a PNG", "image/png")},
    )
    assert response.status_code == 415


def test_avatar_upload_rejects_files_over_limit(client, otp_outbox):
    session = register_and_verify(client)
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
    assert response.status_code == 413


def test_me_without_token_is_401(client):
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_me_with_garbage_token_is_401(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"
