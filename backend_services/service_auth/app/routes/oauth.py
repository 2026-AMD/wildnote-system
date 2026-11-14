"""Browser OAuth broker for the customer web/mobile app, with PKCE code exchange."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: hmac.
import hmac
# Nạp thành phần cần dùng: secrets.
import secrets
# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone
# Nạp thành phần cần dùng: Literal.
from typing import Literal
# Nạp thành phần cần dùng: urlencode, urlsplit.
from urllib.parse import urlencode, urlsplit

# Nạp thành phần cần dùng: APIRouter, Depends, Query.
from fastapi import APIRouter, Depends, Query, Request, Response
# Nạp thành phần cần dùng: RedirectResponse.
from fastapi.responses import RedirectResponse
# Nạp thành phần cần dùng: BaseModel, Field.
from pydantic import BaseModel, Field
# Nạp thành phần cần dùng: select, update.
from sqlalchemy import select, update
# Nạp thành phần cần dùng: IntegrityError.
from sqlalchemy.exc import IntegrityError
# Nạp thành phần cần dùng: Session.
from sqlalchemy.orm import Session

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: oauth.
from app.core import oauth
# Nạp thành phần cần dùng: ApiError.
from app.core.errors import ApiError
# Nạp thành phần cần dùng: hash_opaque_token, hash_password.
from app.core.security import hash_opaque_token, hash_password
# Nạp thành phần cần dùng: get_db.
from app.db.database import get_db
# Nạp thành phần cần dùng: Role, User, UserRole.
from app.db.models_user import Role, User, UserRole
# Nạp thành phần cần dùng: OAuthAccount, OAuthLogin.
from app.models_auth import OAuthAccount, OAuthLogin
# Nạp thành phần cần dùng: ROLE_CUSTOMER, _issue_token_pair, user_payload.
from app.routes.auth import ROLE_CUSTOMER, _issue_token_pair, user_payload
# Nạp thành phần cần dùng: AuthSessionResponse.
from app.routes.schemas import AuthSessionResponse

# Gán giá trị cho router.
router = APIRouter(prefix="/auth/oauth", tags=["Social sign-in"])
# Gán giá trị cho Provider.
Provider = Literal["google", "facebook"]
# Gán giá trị cho COOKIE_PATH.
COOKIE_PATH = "/auth/oauth"
# Gán giá trị cho PRIVATE_HEADERS.
PRIVATE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


# Định nghĩa hàm _now và các bước xử lý của hàm.
def _now() -> datetime:
    # Trả kết quả cho nơi gọi hàm.
    return datetime.now(timezone.utc)


# Định nghĩa hàm _cookie_name và các bước xử lý của hàm.
def _cookie_name(state: str) -> str:
    # Trả kết quả cho nơi gọi hàm.
    return f"wildnote_oauth_{hash_opaque_token(state)[:16]}"


# Expo Go hands the app an ``exp://<tunnel-host>/--/oauth/callback`` deep link whose
# host changes on every ``expo start``, so it cannot be pinned in OAUTH_REDIRECT_URIS
# like the other redirect URIs. Only the app's fixed callback path is accepted, and the
# sign-in code remains bound to the PKCE verifier held by the app.
EXPO_CALLBACK_PATH = "/--/oauth/callback"
# Gán giá trị cho EXPO_CALLBACK_PATHS.
EXPO_CALLBACK_PATHS = {EXPO_CALLBACK_PATH, "/oauth/callback"}
# Gán giá trị cho LOCAL_GATEWAY_URLS.
LOCAL_GATEWAY_URLS = {"http://localhost:8000", "http://127.0.0.1:8000"}


# Định nghĩa hàm _public_url_for_request và các bước xử lý của hàm.
def _public_url_for_request(request: Request) -> str:
    # Gán giá trị cho configured.
    configured = [
        u.strip().rstrip("/") for u in config.OAUTH_PUBLIC_URL.split(",") if u.strip()
    ]
    # Trả kết quả cho nơi gọi hàm.
    return configured[0] if configured else "http://localhost:8000"


# Định nghĩa hàm _check_redirect và các bước xử lý của hàm.
def _check_redirect(uri: str) -> None:
    # Gán giá trị cho parsed.
    parsed = urlsplit(uri)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if parsed.scheme in {"exp", "exps"}:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if (not parsed.netloc or parsed.path not in EXPO_CALLBACK_PATHS or parsed.query
                or parsed.fragment or parsed.username or parsed.password):
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError("SSO_INVALID_REDIRECT", "The app callback URL is not allowed.")
        # Trả kết quả cho nơi gọi hàm.
        return
    # Gán giá trị cho valid_scheme.
    valid_scheme = (parsed.scheme == "https" or
                    (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}) or
                    parsed.scheme == "wildnote")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (uri not in config.OAUTH_REDIRECT_URIS or not valid_scheme or not parsed.netloc
            or parsed.query or parsed.fragment or parsed.username or parsed.password):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_REDIRECT", "The app callback URL is not allowed.")


# Định nghĩa hàm _customer và các bước xử lý của hàm.
def _customer(user: User | None) -> User:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if user is None or not user.is_active:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("ACCOUNT_DISABLED", "This account is inactive.", 403)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not user.is_verified:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("EMAIL_NOT_VERIFIED", "Please verify your email first.", 403)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ROLE_CUSTOMER not in {role.code for role in user.roles}:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("FORBIDDEN", "Use the admin sign-in page for this account.", 403)
    # Trả kết quả cho nơi gọi hàm.
    return user


# Định nghĩa hàm _resolve_user và các bước xử lý của hàm.
def _resolve_user(db: Session, provider: str, identity: oauth.Identity) -> User:
    # Gán giá trị cho account.
    account = db.scalar(select(OAuthAccount).where(
        OAuthAccount.provider == provider, OAuthAccount.provider_subject == identity.subject,
    ))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if account:
        # Trả kết quả cho nơi gọi hàm.
        return _customer(db.get(User, account.user_id))
    # Email equality alone must not link a provider to an existing account.
    if db.scalar(select(User.id).where(User.email == identity.email)):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_ACCOUNT_EXISTS", "This email already has an account. Use your original sign-in method.", 409)
    # Gán giá trị cho role.
    role = db.scalar(select(Role).where(Role.code == ROLE_CUSTOMER))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if role is None:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_NOT_CONFIGURED", "The customer role has not been initialized.", 503)
    # Gán giá trị cho user.
    user = User(email=identity.email, display_name=identity.name, avatar_url=identity.avatar,
                password_hash=hash_password(secrets.token_urlsafe(48)),
                is_active=True, is_verified=True)
    # Gọi db.add để thực hiện bước xử lý.
    db.add(user)
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()
    # Gọi db.add để thực hiện bước xử lý.
    db.add(UserRole(user_id=user.id, role_id=role.id))
    # Gọi db.add để thực hiện bước xử lý.
    db.add(OAuthAccount(user_id=user.id, provider=provider, provider_subject=identity.subject))
    # Gọi db.flush để thực hiện bước xử lý.
    db.flush()
    # Gọi db.refresh để thực hiện bước xử lý.
    db.refresh(user)
    # Trả kết quả cho nơi gọi hàm.
    return user


@router.get("/providers")
def providers(response: Response):
    # Gọi response.headers.update để thực hiện bước xử lý.
    response.headers.update(PRIVATE_HEADERS)
    # Trả kết quả cho nơi gọi hàm.
    return {provider: oauth.configured(provider) for provider in oauth.PROVIDERS}


@router.get("/{provider}/authorize")
def authorize(
    provider: Provider,
    request: Request,
    redirect_uri: str = Query(max_length=2048),
    state: str = Query(min_length=16, max_length=256, pattern=r"^[A-Za-z0-9._~-]+$"),
    code_challenge: str = Query(pattern=r"^[A-Za-z0-9_-]{43}$"),
    code_challenge_method: Literal["S256"] = Query(),
    response_type: Literal["code"] = Query(),
    db: Session = Depends(get_db),
):
    # Gọi _check_redirect để thực hiện bước xử lý.
    _check_redirect(redirect_uri)
    # Gán giá trị cho public_url.
    public_url = _public_url_for_request(request)
    # Gán giá trị cho (server_state, browser_secret).
    server_state, browser_secret = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    # Gán giá trị cho (nonce, verifier).
    nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    # Gán giá trị cho destination.
    destination = oauth.authorization_url(provider, server_state, nonce, verifier, public_url)
    # Gọi db.add để thực hiện bước xử lý.
    db.add(OAuthLogin(
        state_hash=hash_opaque_token(server_state), provider=provider, redirect_uri=redirect_uri,
        client_state=state, code_challenge=code_challenge,
        browser_hash=hash_opaque_token(browser_secret), nonce=nonce, provider_verifier=verifier,
        expires_at=_now() + timedelta(minutes=10),
    ))
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Gán giá trị cho response.
    response = RedirectResponse(destination, status_code=302, headers=PRIVATE_HEADERS)
    # Gọi response.set_cookie để thực hiện bước xử lý.
    response.set_cookie(_cookie_name(server_state), browser_secret, max_age=600,
                        httponly=True, samesite="lax", path=COOKIE_PATH,
                        secure=public_url.startswith("https://"))
    # Trả kết quả cho nơi gọi hàm.
    return response


@router.get("/{provider}/callback")
def callback(
    provider: Provider, request: Request,
    state: str = Query(min_length=16, max_length=256),
    code: str | None = Query(default=None, max_length=4096),
    error: str | None = Query(default=None, max_length=256),
    db: Session = Depends(get_db),
):
    # Gán giá trị cho state_hash.
    state_hash = hash_opaque_token(state)
    # Gán giá trị cho attempt.
    attempt = db.get(OAuthLogin, state_hash)
    # Gán giá trị cho cookie.
    cookie = request.cookies.get(_cookie_name(state), "")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (attempt is None or attempt.provider != provider or not cookie or
            not hmac.compare_digest(attempt.browser_hash, hash_opaque_token(cookie))):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_STATE", "This sign-in session is invalid. Start again.")
    # Gọi _check_redirect để thực hiện bước xử lý.
    _check_redirect(attempt.redirect_uri)
    # Gán giá trị cho claimed.
    claimed = db.execute(update(OAuthLogin).where(
        OAuthLogin.state_hash == state_hash, OAuthLogin.callback_used_at.is_(None),
        OAuthLogin.expires_at > _now(),
    ).values(callback_used_at=_now()), execution_options={"synchronize_session": False})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if claimed.rowcount != 1:
        # Gọi db.rollback để thực hiện bước xử lý.
        db.rollback()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_STATE", "This sign-in session expired or was already used.")
    # Commit before contacting the provider so parallel callbacks cannot replay it.
    db.commit()
    # Gán giá trị cho public_url.
    public_url = _public_url_for_request(request)
    # Gán giá trị cho params.
    params = {"state": attempt.client_state}
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if error:
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError("SSO_CANCELLED", "Sign-in was cancelled.")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not code:
            # Báo lỗi để nơi gọi xử lý.
            raise ApiError("SSO_INVALID_IDENTITY", "The provider did not return a sign-in code.")
        # Gán giá trị cho identity.
        identity = oauth.fetch_identity(provider, code, attempt.nonce, attempt.provider_verifier, public_url)
        # Gán giá trị cho user.
        user = _resolve_user(db, provider, identity)
        # Gán giá trị cho login_code.
        login_code = secrets.token_urlsafe(32)
        # Gán giá trị cho attempt.user_id.
        attempt.user_id = user.id
        # Gán giá trị cho attempt.code_hash.
        attempt.code_hash = hash_opaque_token(login_code)
        # Gán giá trị cho attempt.expires_at.
        attempt.expires_at = _now() + timedelta(seconds=60)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Gán giá trị cho params['code'].
        params["code"] = login_code
    except IntegrityError:
        # Gọi db.rollback để thực hiện bước xử lý.
        db.rollback()
        # Gán giá trị cho params['error'].
        params["error"] = "SSO_ACCOUNT_EXISTS"
    except ApiError as exc:
        # Gọi db.rollback để thực hiện bước xử lý.
        db.rollback()
        # Gán giá trị cho params['error'].
        params["error"] = exc.code
    # Gán giá trị cho response.
    response = RedirectResponse(f"{attempt.redirect_uri}?{urlencode(params)}", status_code=302,
                                headers=PRIVATE_HEADERS)
    # Gọi response.delete_cookie để thực hiện bước xử lý.
    response.delete_cookie(_cookie_name(state), path=COOKIE_PATH)
    # Trả kết quả cho nơi gọi hàm.
    return response


# Định nghĩa lớp ExchangeRequest để nhóm dữ liệu và hành vi liên quan.
class ExchangeRequest(BaseModel):
    # Gán giá trị cho code.
    code: str = Field(min_length=32, max_length=128)
    # Gán giá trị cho codeVerifier.
    codeVerifier: str = Field(min_length=43, max_length=128, pattern=r"^[A-Za-z0-9._~-]+$")
    # Gán giá trị cho redirectUri.
    redirectUri: str = Field(max_length=2048)


@router.post("/exchange", response_model=AuthSessionResponse)
def exchange(body: ExchangeRequest, response: Response, db: Session = Depends(get_db)):
    # Gọi response.headers.update để thực hiện bước xử lý.
    response.headers.update(PRIVATE_HEADERS)
    # Gọi _check_redirect để thực hiện bước xử lý.
    _check_redirect(body.redirectUri)
    # Gán giá trị cho attempt.
    attempt = db.scalar(select(OAuthLogin).where(OAuthLogin.code_hash == hash_opaque_token(body.code)))
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if (attempt is None or attempt.redirect_uri != body.redirectUri or not attempt.user_id or
            not hmac.compare_digest(attempt.code_challenge, oauth.pkce_challenge(body.codeVerifier))):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_CODE", "This sign-in code is invalid. Start again.")
    # Gán giá trị cho consumed.
    consumed = db.execute(update(OAuthLogin).where(
        OAuthLogin.state_hash == attempt.state_hash, OAuthLogin.exchanged_at.is_(None),
        OAuthLogin.expires_at > _now(), OAuthLogin.callback_used_at.is_not(None),
    ).values(exchanged_at=_now()), execution_options={"synchronize_session": False})
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if consumed.rowcount != 1:
        # Gọi db.rollback để thực hiện bước xử lý.
        db.rollback()
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_INVALID_CODE", "This sign-in code expired or was already used.")
    # Gán giá trị cho user.
    user = _customer(db.get(User, attempt.user_id))
    # Gán giá trị cho tokens.
    tokens = _issue_token_pair(db, user)
    # Gán giá trị cho result.
    result = AuthSessionResponse(user=user_payload(user), tokens=tokens)
    # Gọi db.commit để thực hiện bước xử lý.
    db.commit()
    # Trả kết quả cho nơi gọi hàm.
    return result
