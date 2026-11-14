"""SSO contract and security tests; external providers are simulated, not bypassed in production."""
# Nạp thành phần cần dùng: time.
import time
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone
# Nạp thành phần cần dùng: parse_qs, urlsplit.
from urllib.parse import parse_qs, urlsplit

# Nạp thành phần cần dùng: httpx.
import httpx
# Nạp thành phần cần dùng: pytest.
import pytest
# Nạp thành phần cần dùng: rsa.
from cryptography.hazmat.primitives.asymmetric import rsa
# Nạp thành phần cần dùng: serialization.
from cryptography.hazmat.primitives import serialization
# Nạp thành phần cần dùng: jwk, jwt.
from jose import jwk, jwt
# Nạp thành phần cần dùng: func, select, update.
from sqlalchemy import func, select, update

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: oauth.
from app.core import oauth
# Nạp thành phần cần dùng: ApiError.
from app.core.errors import ApiError
# Nạp thành phần cần dùng: hash_opaque_token.
from app.core.security import hash_opaque_token
# Nạp thành phần cần dùng: SessionLocal.
from app.db.database import SessionLocal
# Nạp thành phần cần dùng: User, UserRole, Role.
from app.db.models_user import User, UserRole, Role
# Nạp thành phần cần dùng: OAuthAccount, OAuthLogin.
from app.models_auth import OAuthAccount, OAuthLogin
# Nạp thành phần cần dùng: register_and_verify, unique_email.
from tests.helpers import register_and_verify, unique_email

# Gán giá trị cho REDIRECT.
REDIRECT = "http://localhost:8081/oauth/callback"
# Gán giá trị cho VERIFIER.
VERIFIER = "valid-code-verifier-" + "a" * 48


@pytest.fixture()
def provider_config(monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "GOOGLE_CLIENT_ID", "test-google-client")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "test-google-secret")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "FACEBOOK_APP_ID", "test-facebook-app")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "FACEBOOK_APP_SECRET", "test-facebook-secret")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "FACEBOOK_GRAPH_VERSION", "v99.0")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "OAUTH_PUBLIC_URL", "http://testserver")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "OAUTH_REDIRECT_URIS", [REDIRECT, "wildnote://oauth/callback"])


@pytest.fixture()
def identity(provider_config, monkeypatch):
    # Gán giá trị cho value.
    value = oauth.Identity(uuid.uuid4().hex, unique_email(), "Social User", "https://example.com/avatar.jpg")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(oauth, "fetch_identity", lambda *args: value)
    # Trả kết quả cho nơi gọi hàm.
    return value


# Định nghĩa hàm begin và các bước xử lý của hàm.
def begin(client, provider="google", **overrides):
    # Gán giá trị cho params.
    params = {"redirect_uri": REDIRECT, "state": uuid.uuid4().hex,
              "code_challenge": oauth.pkce_challenge(VERIFIER),
              "code_challenge_method": "S256", "response_type": "code"}
    # Gọi params.update để thực hiện bước xử lý.
    params.update(overrides)
    # Trả kết quả cho nơi gọi hàm.
    return client.get(f"/auth/oauth/{provider}/authorize", params=params, follow_redirects=False)


# Định nghĩa hàm finish và các bước xử lý của hàm.
def finish(client, start, provider="google", **overrides):
    # Gán giá trị cho params.
    params = {"state": parse_qs(urlsplit(start.headers["location"]).query)["state"][0], "code": "provider-code"}
    # Gọi params.update để thực hiện bước xử lý.
    params.update(overrides)
    # Trả kết quả cho nơi gọi hàm.
    return client.get(f"/auth/oauth/{provider}/callback", params=params, follow_redirects=False)


# Định nghĩa hàm redeem và các bước xử lý của hàm.
def redeem(client, callback, **overrides):
    # Gán giá trị cho body.
    body = {"code": parse_qs(urlsplit(callback.headers["location"]).query)["code"][0],
            "codeVerifier": VERIFIER, "redirectUri": REDIRECT}
    # Gọi body.update để thực hiện bước xử lý.
    body.update(overrides)
    # Trả kết quả cho nơi gọi hàm.
    return client.post("/auth/oauth/exchange", json=body)


@pytest.mark.parametrize("provider", oauth.PROVIDERS)
def test_customer_signin_and_repeat_uses_same_account(client, identity, provider):
    # Gán giá trị cho start.
    start = begin(client, provider)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert start.status_code == 302
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "HttpOnly" in start.headers["set-cookie"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "SameSite=lax" in start.headers["set-cookie"]
    # Gán giá trị cho callback.
    callback = finish(client, start, provider)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert callback.status_code == 302
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "accessToken" not in callback.headers["location"]
    # Gán giá trị cho response.
    response = redeem(client, callback)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200, response.text
    # Gán giá trị cho data.
    data = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert data["user"]["email"] == identity.email
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert data["user"]["role"] == "CITIZEN"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert data["tokens"]["accessToken"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.headers["cache-control"] == "no-store"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {data['tokens']['accessToken']}"}).status_code == 200
    # Gán giá trị cho again.
    again = redeem(client, finish(client, begin(client, provider), provider))
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert again.status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert again.json()["user"]["id"] == data["user"]["id"]
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert db.scalar(select(func.count()).select_from(OAuthAccount).where(OAuthAccount.provider_subject == identity.subject)) == 1
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.post("/auth/refresh", json={"refreshToken": data["tokens"]["refreshToken"]}).status_code == 200


@pytest.mark.parametrize("redirect", ["https://evil.example/callback", REDIRECT + "?next=evil", "http://localhost:8081.evil.example/oauth/callback"])
def test_rejects_unlisted_redirect(client, provider_config, redirect):
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert begin(client, redirect_uri=redirect).json()["code"] == "SSO_INVALID_REDIRECT"


# Định nghĩa hàm test_native_redirect_and_https_cookie và các bước xử lý của hàm.
def test_native_redirect_and_https_cookie(client, provider_config):
    # Gán giá trị cho start.
    start = begin(client, redirect_uri="wildnote://oauth/callback")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert start.status_code == 302
    # Gán giá trị cho config.OAUTH_PUBLIC_URL.
    config.OAUTH_PUBLIC_URL = "https://api.example.com"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "Secure" in begin(client).headers["set-cookie"]


# Gán giá trị cho EXP_REDIRECT.
EXP_REDIRECT = "exp://c-theadmin-gcllz1-mw7z3vnk4ri2f6gd.on.expo.app/--/oauth/callback"


# Định nghĩa hàm test_expo_go_signin_roundtrip và các bước xử lý của hàm.
def test_expo_go_signin_roundtrip(client, identity, provider_config):
    """Expo Go hands the app an exp:// deep link whose host changes on every restart,
    so it cannot be pinned in OAUTH_REDIRECT_URIS like the other redirect URIs."""
    # Gán giá trị cho start.
    start = begin(client, redirect_uri=EXP_REDIRECT)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert start.status_code == 302
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "accounts.google.com" in start.headers["location"]
    # Gán giá trị cho callback.
    callback = finish(client, start)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert callback.status_code == 302
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert callback.headers["location"].startswith(EXP_REDIRECT + "?")
    # Gán giá trị cho body.
    body = {"code": parse_qs(urlsplit(callback.headers["location"]).query)["code"][0],
            "codeVerifier": VERIFIER, "redirectUri": EXP_REDIRECT}
    # Gán giá trị cho response.
    response = client.post("/auth/oauth/exchange", json=body)
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200, response.text
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["user"]["email"] == identity.email


@pytest.mark.parametrize("redirect", [
    "exp://host/--/other",
    "exp://host/--/oauth/callback?next=evil",
    "exp://host/--/oauth/callback#frag",
    "exp:///oauth/callback",
    "exp://user@host/--/oauth/callback",
    "javascript:alert(1)",
])
# Định nghĩa hàm test_expo_go_redirect_still_constrained và các bước xử lý của hàm.
def test_expo_go_redirect_still_constrained(client, provider_config, redirect):
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert begin(client, redirect_uri=redirect).json()["code"] == "SSO_INVALID_REDIRECT"


@pytest.mark.parametrize("changes", [{"code_challenge_method": "plain"}, {"code_challenge": "short"}, {"state": "short"}])
def test_requires_pkce_and_state(client, provider_config, changes):
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert begin(client, **changes).status_code == 422


# Định nghĩa hàm test_provider_disabled_without_credentials và các bước xử lý của hàm.
def test_provider_disabled_without_credentials(client, provider_config, monkeypatch):
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert client.get("/auth/oauth/providers").json() == {"google": False, "facebook": True}
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert begin(client).status_code == 503


# Định nghĩa hàm test_callback_requires_same_browser_and_state và các bước xử lý của hàm.
def test_callback_requires_same_browser_and_state(client, identity):
    # Gán giá trị cho start.
    start = begin(client)
    # Gọi client.cookies.clear để thực hiện bước xử lý.
    client.cookies.clear()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert finish(client, start).json()["code"] == "SSO_INVALID_STATE"


# Định nghĩa hàm test_callback_cannot_mix_providers và các bước xử lý của hàm.
def test_callback_cannot_mix_providers(client, identity):
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert finish(client, begin(client), "facebook").json()["code"] == "SSO_INVALID_STATE"


# Định nghĩa hàm test_callback_rejects_expired_state và các bước xử lý của hàm.
def test_callback_rejects_expired_state(client, identity):
    # Gán giá trị cho start.
    start = begin(client)
    # Gán giá trị cho state.
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho row.
        row = db.get(OAuthLogin, hash_opaque_token(state))
        # Gán giá trị cho row.expires_at.
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert finish(client, start).json()["code"] == "SSO_INVALID_STATE"


# Định nghĩa hàm test_cancellation_returns_to_app_and_consumes_state và các bước xử lý của hàm.
def test_cancellation_returns_to_app_and_consumes_state(client, identity):
    # Gán giá trị cho start.
    start = begin(client)
    # Gán giá trị cho cancelled.
    cancelled = finish(client, start, error="access_denied")
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert parse_qs(urlsplit(cancelled.headers["location"]).query)["error"] == ["SSO_CANCELLED"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert finish(client, start).status_code == 400


# Định nghĩa hàm test_pkce_and_single_use_code và các bước xử lý của hàm.
def test_pkce_and_single_use_code(client, identity):
    # Gán giá trị cho callback.
    callback = finish(client, begin(client))
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback, codeVerifier="b" * 64).json()["code"] == "SSO_INVALID_CODE"
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback, redirectUri="wildnote://oauth/callback").status_code == 400
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback).status_code == 200
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback).json()["code"] == "SSO_INVALID_CODE"


# Định nghĩa hàm test_code_expires và các bước xử lý của hàm.
def test_code_expires(client, identity):
    # Gán giá trị cho callback.
    callback = finish(client, begin(client))
    # Gán giá trị cho code.
    code = parse_qs(urlsplit(callback.headers["location"]).query)["code"][0]
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(update(OAuthLogin).where(OAuthLogin.code_hash == hash_opaque_token(code)).values(
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback).status_code == 400


# Định nghĩa hàm test_never_links_existing_email_without_proof và các bước xử lý của hàm.
def test_never_links_existing_email_without_proof(client, identity):
    # Gọi register_and_verify để thực hiện bước xử lý.
    register_and_verify(client, email=identity.email)
    # Gán giá trị cho response.
    response = finish(client, begin(client))
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert parse_qs(urlsplit(response.headers["location"]).query)["error"] == ["SSO_ACCOUNT_EXISTS"]
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert db.scalar(select(OAuthAccount).where(OAuthAccount.provider_subject == identity.subject)) is None


@pytest.mark.parametrize("change", ["disabled", "admin", "unverified"])
def test_account_status_rechecked_before_issuing_tokens(client, identity, change):
    # Gán giá trị cho callback.
    callback = finish(client, begin(client))
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho user.
        user = db.scalar(select(User).where(User.email == identity.email))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if change == "disabled":
            # Gán giá trị cho user.is_active.
            user.is_active = False
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        elif change == "unverified":
            # Gán giá trị cho user.is_verified.
            user.is_verified = False
        else:
            # Gán giá trị cho assignment.
            assignment = db.scalar(select(UserRole).where(UserRole.user_id == user.id))
            # Gán giá trị cho assignment.role_id.
            assignment.role_id = db.scalar(select(Role.id).where(Role.code == "super_admin"))
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert redeem(client, callback).status_code == 403


# Định nghĩa hàm test_provider_failure_is_sanitized và các bước xử lý của hàm.
def test_provider_failure_is_sanitized(client, identity, monkeypatch):
    # Định nghĩa hàm fail và các bước xử lý của hàm.
    def fail(*args):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_IDENTITY", "private-provider-detail")
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(oauth, "fetch_identity", fail)
    # Gán giá trị cho callback.
    callback = finish(client, begin(client))
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "private-provider-detail" not in callback.headers["location"]
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert "SSO_INVALID_IDENTITY" in callback.headers["location"]


# Định nghĩa hàm mock_transport và các bước xử lý của hàm.
def mock_transport(monkeypatch, handler):
    # Gán giá trị cho original.
    original = httpx.Client
    # Gọi monkeypatch.setattr để thực hiện bước xử lý.
    monkeypatch.setattr(oauth.httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))


@pytest.mark.parametrize("invalid", [None, "aud", "iss", "exp", "nonce", "email_verified", "signature"])
def test_google_validates_signed_identity(provider_config, monkeypatch, invalid):
    # Gán giá trị cho private.
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    # Gán giá trị cho public_jwk.
    public_jwk = jwk.construct(private.public_key(), algorithm="RS256").to_dict()
    # Gán giá trị cho claims.
    claims = {"sub": "google-subject", "aud": config.GOOGLE_CLIENT_ID,
              "iss": "https://accounts.google.com", "exp": int(time.time()) + 300,
              "iat": int(time.time()), "nonce": "expected-nonce", "email_verified": True,
              "email": "social@example.com", "name": "User"}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if invalid in {"aud", "iss", "nonce"}:
        # Gán giá trị cho claims[invalid].
        claims[invalid] = "wrong"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    elif invalid == "exp":
        # Gán giá trị cho claims['exp'].
        claims["exp"] = int(time.time()) - 600
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    elif invalid == "email_verified":
        # Gán giá trị cho claims['email_verified'].
        claims["email_verified"] = False
    # Gán giá trị cho signing_key.
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048) if invalid == "signature" else private
    # Gán giá trị cho pem.
    pem = signing_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption())
    # Gán giá trị cho token.
    token = jwt.encode(claims, pem, algorithm="RS256")
    # Định nghĩa hàm handler và các bước xử lý của hàm.
    def handler(request):
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if request.url.path == "/token":
            # Gán giá trị cho payload.
            payload = parse_qs(request.content.decode())
            # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
            assert payload["client_secret"] == [config.GOOGLE_CLIENT_SECRET]
            # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
            assert payload["code_verifier"] == [VERIFIER]
            # Trả kết quả cho nơi gọi hàm.
            return httpx.Response(200, json={"id_token": token})
        # Trả kết quả cho nơi gọi hàm.
        return httpx.Response(200, json={"keys": [public_jwk]})
    # Gọi mock_transport để thực hiện bước xử lý.
    mock_transport(monkeypatch, handler)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if invalid:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with pytest.raises(ApiError, match="Could not verify"):
            # Gọi oauth.fetch_identity để thực hiện bước xử lý.
            oauth.fetch_identity("google", "code", "expected-nonce", VERIFIER)
    else:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert oauth.fetch_identity("google", "code", "expected-nonce", VERIFIER).subject == "google-subject"


@pytest.mark.parametrize("invalid", [None, "app_id", "user_id", "is_valid", "expires_at", "data_access_expires_at", "email"])
def test_facebook_validates_app_subject_and_expiry(provider_config, monkeypatch, invalid):
    # Gán giá trị cho debug.
    debug = {"is_valid": True, "type": "USER", "app_id": config.FACEBOOK_APP_ID,
             "user_id": "facebook-subject", "expires_at": int(time.time()) + 300,
             "data_access_expires_at": int(time.time()) + 600}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if invalid in {"app_id", "user_id"}:
        # Gán giá trị cho debug[invalid].
        debug[invalid] = "wrong"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    elif invalid == "is_valid":
        # Gán giá trị cho debug[invalid].
        debug[invalid] = False
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    elif invalid in {"expires_at", "data_access_expires_at"}:
        # Gán giá trị cho debug[invalid].
        debug[invalid] = 1
    # Định nghĩa hàm handler và các bước xử lý của hàm.
    def handler(request):
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if request.url.path.endswith("/oauth/access_token"):
            # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
            assert request.method == "POST"
            # Trả kết quả cho nơi gọi hàm.
            return httpx.Response(200, json={"access_token": "fb-access"})
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if request.url.path.endswith("/debug_token"):
            # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
            assert request.headers["Authorization"].startswith("Bearer test-facebook-app|")
            # Trả kết quả cho nơi gọi hàm.
            return httpx.Response(200, json={"data": debug})
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert request.headers["Authorization"] == "Bearer fb-access"
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert request.url.params["appsecret_proof"]
        # Trả kết quả cho nơi gọi hàm.
        return httpx.Response(200, json={"id": "facebook-subject", "name": "User",
                                        "email": None if invalid == "email" else "social@example.com"})
    # Gọi mock_transport để thực hiện bước xử lý.
    mock_transport(monkeypatch, handler)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if invalid:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with pytest.raises(ApiError):
            # Gọi oauth.fetch_identity để thực hiện bước xử lý.
            oauth.fetch_identity("facebook", "code", "nonce", VERIFIER)
    else:
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert oauth.fetch_identity("facebook", "code", "nonce", VERIFIER).subject == "facebook-subject"
