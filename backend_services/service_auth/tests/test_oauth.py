"""SSO contract and security tests; external providers are simulated, not bypassed in production."""
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from jose import jwk, jwt
from sqlalchemy import func, select, update

from app import config
from app.core import oauth
from app.core.errors import ApiError
from app.core.security import hash_opaque_token
from app.db.database import SessionLocal
from app.db.models_user import User, UserRole, Role
from app.models_auth import OAuthAccount, OAuthLogin
from tests.helpers import register_and_verify, unique_email

REDIRECT = "http://localhost:8081/oauth/callback"
VERIFIER = "valid-code-verifier-" + "a" * 48


@pytest.fixture()
def provider_config(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_ID", "test-google-client")
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setattr(config, "FACEBOOK_APP_ID", "test-facebook-app")
    monkeypatch.setattr(config, "FACEBOOK_APP_SECRET", "test-facebook-secret")
    monkeypatch.setattr(config, "FACEBOOK_GRAPH_VERSION", "v99.0")
    monkeypatch.setattr(config, "OAUTH_PUBLIC_URL", "http://testserver")
    monkeypatch.setattr(config, "OAUTH_REDIRECT_URIS", [REDIRECT, "wildnote://oauth/callback"])


@pytest.fixture()
def identity(provider_config, monkeypatch):
    value = oauth.Identity(uuid.uuid4().hex, unique_email(), "Social User", "https://example.com/avatar.jpg")
    monkeypatch.setattr(oauth, "fetch_identity", lambda *args: value)
    return value


def begin(client, provider="google", **overrides):
    params = {"redirect_uri": REDIRECT, "state": uuid.uuid4().hex,
              "code_challenge": oauth.pkce_challenge(VERIFIER),
              "code_challenge_method": "S256", "response_type": "code"}
    params.update(overrides)
    return client.get(f"/auth/oauth/{provider}/authorize", params=params, follow_redirects=False)


def finish(client, start, provider="google", **overrides):
    params = {"state": parse_qs(urlsplit(start.headers["location"]).query)["state"][0], "code": "provider-code"}
    params.update(overrides)
    return client.get(f"/auth/oauth/{provider}/callback", params=params, follow_redirects=False)


def redeem(client, callback, **overrides):
    body = {"code": parse_qs(urlsplit(callback.headers["location"]).query)["code"][0],
            "codeVerifier": VERIFIER, "redirectUri": REDIRECT}
    body.update(overrides)
    return client.post("/auth/oauth/exchange", json=body)


@pytest.mark.parametrize("provider", oauth.PROVIDERS)
def test_customer_signin_and_repeat_uses_same_account(client, identity, provider):
    start = begin(client, provider)
    assert start.status_code == 302
    assert "HttpOnly" in start.headers["set-cookie"]
    assert "SameSite=lax" in start.headers["set-cookie"]
    callback = finish(client, start, provider)
    assert callback.status_code == 302
    assert "accessToken" not in callback.headers["location"]
    response = redeem(client, callback)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["user"]["email"] == identity.email
    assert data["user"]["role"] == "CITIZEN"
    assert data["tokens"]["accessToken"]
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {data['tokens']['accessToken']}"}).status_code == 200
    again = redeem(client, finish(client, begin(client, provider), provider))
    assert again.status_code == 200
    assert again.json()["user"]["id"] == data["user"]["id"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(OAuthAccount).where(OAuthAccount.provider_subject == identity.subject)) == 1
    assert client.post("/auth/refresh", json={"refreshToken": data["tokens"]["refreshToken"]}).status_code == 200


@pytest.mark.parametrize("redirect", ["https://evil.example/callback", REDIRECT + "?next=evil", "http://localhost:8081.evil.example/oauth/callback"])
def test_rejects_unlisted_redirect(client, provider_config, redirect):
    assert begin(client, redirect_uri=redirect).json()["code"] == "SSO_INVALID_REDIRECT"


def test_native_redirect_and_https_cookie(client, provider_config):
    start = begin(client, redirect_uri="wildnote://oauth/callback")
    assert start.status_code == 302
    config.OAUTH_PUBLIC_URL = "https://api.example.com"
    assert "Secure" in begin(client).headers["set-cookie"]


EXP_REDIRECT = "exp://c-theadmin-gcllz1-mw7z3vnk4ri2f6gd.on.expo.app/--/oauth/callback"


def test_expo_go_signin_roundtrip(client, identity, provider_config):
    """Expo Go hands the app an exp:// deep link whose host changes on every restart,
    so it cannot be pinned in OAUTH_REDIRECT_URIS like the other redirect URIs."""
    start = begin(client, redirect_uri=EXP_REDIRECT)
    assert start.status_code == 302
    assert "accounts.google.com" in start.headers["location"]
    callback = finish(client, start)
    assert callback.status_code == 302
    assert callback.headers["location"].startswith(EXP_REDIRECT + "?")
    body = {"code": parse_qs(urlsplit(callback.headers["location"]).query)["code"][0],
            "codeVerifier": VERIFIER, "redirectUri": EXP_REDIRECT}
    response = client.post("/auth/oauth/exchange", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["user"]["email"] == identity.email


@pytest.mark.parametrize("redirect", [
    "exp://host/--/other",
    "exp://host/--/oauth/callback?next=evil",
    "exp://host/--/oauth/callback#frag",
    "exp:///oauth/callback",
    "exp://user@host/--/oauth/callback",
    "javascript:alert(1)",
])
def test_expo_go_redirect_still_constrained(client, provider_config, redirect):
    assert begin(client, redirect_uri=redirect).json()["code"] == "SSO_INVALID_REDIRECT"


@pytest.mark.parametrize("changes", [{"code_challenge_method": "plain"}, {"code_challenge": "short"}, {"state": "short"}])
def test_requires_pkce_and_state(client, provider_config, changes):
    assert begin(client, **changes).status_code == 422


def test_provider_disabled_without_credentials(client, provider_config, monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "")
    assert client.get("/auth/oauth/providers").json() == {"google": False, "facebook": True}
    assert begin(client).status_code == 503


def test_callback_requires_same_browser_and_state(client, identity):
    start = begin(client)
    client.cookies.clear()
    assert finish(client, start).json()["code"] == "SSO_INVALID_STATE"


def test_callback_cannot_mix_providers(client, identity):
    assert finish(client, begin(client), "facebook").json()["code"] == "SSO_INVALID_STATE"


def test_callback_rejects_expired_state(client, identity):
    start = begin(client)
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    with SessionLocal() as db:
        row = db.get(OAuthLogin, hash_opaque_token(state))
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    assert finish(client, start).json()["code"] == "SSO_INVALID_STATE"


def test_cancellation_returns_to_app_and_consumes_state(client, identity):
    start = begin(client)
    cancelled = finish(client, start, error="access_denied")
    assert parse_qs(urlsplit(cancelled.headers["location"]).query)["error"] == ["SSO_CANCELLED"]
    assert finish(client, start).status_code == 400


def test_pkce_and_single_use_code(client, identity):
    callback = finish(client, begin(client))
    assert redeem(client, callback, codeVerifier="b" * 64).json()["code"] == "SSO_INVALID_CODE"
    assert redeem(client, callback, redirectUri="wildnote://oauth/callback").status_code == 400
    assert redeem(client, callback).status_code == 200
    assert redeem(client, callback).json()["code"] == "SSO_INVALID_CODE"


def test_code_expires(client, identity):
    callback = finish(client, begin(client))
    code = parse_qs(urlsplit(callback.headers["location"]).query)["code"][0]
    with SessionLocal() as db:
        db.execute(update(OAuthLogin).where(OAuthLogin.code_hash == hash_opaque_token(code)).values(
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        db.commit()
    assert redeem(client, callback).status_code == 400


def test_never_links_existing_email_without_proof(client, identity):
    register_and_verify(client, email=identity.email)
    response = finish(client, begin(client))
    assert parse_qs(urlsplit(response.headers["location"]).query)["error"] == ["SSO_ACCOUNT_EXISTS"]
    with SessionLocal() as db:
        assert db.scalar(select(OAuthAccount).where(OAuthAccount.provider_subject == identity.subject)) is None


@pytest.mark.parametrize("change", ["disabled", "admin", "unverified"])
def test_account_status_rechecked_before_issuing_tokens(client, identity, change):
    callback = finish(client, begin(client))
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == identity.email))
        if change == "disabled":
            user.is_active = False
        elif change == "unverified":
            user.is_verified = False
        else:
            assignment = db.scalar(select(UserRole).where(UserRole.user_id == user.id))
            assignment.role_id = db.scalar(select(Role.id).where(Role.code == "super_admin"))
        db.commit()
    assert redeem(client, callback).status_code == 403


def test_provider_failure_is_sanitized(client, identity, monkeypatch):
    def fail(*args):
        raise ApiError("SSO_INVALID_IDENTITY", "private-provider-detail")
    monkeypatch.setattr(oauth, "fetch_identity", fail)
    callback = finish(client, begin(client))
    assert "private-provider-detail" not in callback.headers["location"]
    assert "SSO_INVALID_IDENTITY" in callback.headers["location"]


def mock_transport(monkeypatch, handler):
    original = httpx.Client
    monkeypatch.setattr(oauth.httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))


@pytest.mark.parametrize("invalid", [None, "aud", "iss", "exp", "nonce", "email_verified", "signature"])
def test_google_validates_signed_identity(provider_config, monkeypatch, invalid):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = jwk.construct(private.public_key(), algorithm="RS256").to_dict()
    claims = {"sub": "google-subject", "aud": config.GOOGLE_CLIENT_ID,
              "iss": "https://accounts.google.com", "exp": int(time.time()) + 300,
              "iat": int(time.time()), "nonce": "expected-nonce", "email_verified": True,
              "email": "social@example.com", "name": "User"}
    if invalid in {"aud", "iss", "nonce"}:
        claims[invalid] = "wrong"
    elif invalid == "exp":
        claims["exp"] = int(time.time()) - 600
    elif invalid == "email_verified":
        claims["email_verified"] = False
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048) if invalid == "signature" else private
    pem = signing_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption())
    token = jwt.encode(claims, pem, algorithm="RS256")
    def handler(request):
        if request.url.path == "/token":
            payload = parse_qs(request.content.decode())
            assert payload["client_secret"] == [config.GOOGLE_CLIENT_SECRET]
            assert payload["code_verifier"] == [VERIFIER]
            return httpx.Response(200, json={"id_token": token})
        return httpx.Response(200, json={"keys": [public_jwk]})
    mock_transport(monkeypatch, handler)
    if invalid:
        with pytest.raises(ApiError, match="Could not verify"):
            oauth.fetch_identity("google", "code", "expected-nonce", VERIFIER)
    else:
        assert oauth.fetch_identity("google", "code", "expected-nonce", VERIFIER).subject == "google-subject"


@pytest.mark.parametrize("invalid", [None, "app_id", "user_id", "is_valid", "expires_at", "data_access_expires_at", "email"])
def test_facebook_validates_app_subject_and_expiry(provider_config, monkeypatch, invalid):
    debug = {"is_valid": True, "type": "USER", "app_id": config.FACEBOOK_APP_ID,
             "user_id": "facebook-subject", "expires_at": int(time.time()) + 300,
             "data_access_expires_at": int(time.time()) + 600}
    if invalid in {"app_id", "user_id"}:
        debug[invalid] = "wrong"
    elif invalid == "is_valid":
        debug[invalid] = False
    elif invalid in {"expires_at", "data_access_expires_at"}:
        debug[invalid] = 1
    def handler(request):
        if request.url.path.endswith("/oauth/access_token"):
            assert request.method == "POST"
            return httpx.Response(200, json={"access_token": "fb-access"})
        if request.url.path.endswith("/debug_token"):
            assert request.headers["Authorization"].startswith("Bearer test-facebook-app|")
            return httpx.Response(200, json={"data": debug})
        assert request.headers["Authorization"] == "Bearer fb-access"
        assert request.url.params["appsecret_proof"]
        return httpx.Response(200, json={"id": "facebook-subject", "name": "User",
                                        "email": None if invalid == "email" else "social@example.com"})
    mock_transport(monkeypatch, handler)
    if invalid:
        with pytest.raises(ApiError):
            oauth.fetch_identity("facebook", "code", "nonce", VERIFIER)
    else:
        assert oauth.fetch_identity("facebook", "code", "nonce", VERIFIER).subject == "facebook-subject"
