"""Browser OAuth broker for the customer web/mobile app, with PKCE code exchange."""
from __future__ import annotations

import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal
from urllib.parse import urlencode, urlsplit

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import config
from app.core import oauth
from app.core.errors import ApiError
from app.core.security import hash_opaque_token, hash_password
from app.db.database import get_db
from app.db.models_user import Role, User, UserRole
from app.models_auth import OAuthAccount, OAuthLogin
from app.routes.auth import ROLE_CUSTOMER, _issue_token_pair, user_payload
from app.routes.schemas import AuthSessionResponse

router = APIRouter(prefix="/auth/oauth", tags=["Social sign-in"])
Provider = Literal["google", "facebook"]
COOKIE_PATH = "/auth/oauth"
PRIVATE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _cookie_name(state: str) -> str:
    return f"wildnote_oauth_{hash_opaque_token(state)[:16]}"


# Expo Go hands the app an ``exp://<tunnel-host>/--/oauth/callback`` deep link whose
# host changes on every ``expo start``, so it cannot be pinned in OAUTH_REDIRECT_URIS
# like the other redirect URIs. Only the app's fixed callback path is accepted, and the
# sign-in code remains bound to the PKCE verifier held by the app.
EXPO_CALLBACK_PATH = "/--/oauth/callback"
EXPO_CALLBACK_PATHS = {EXPO_CALLBACK_PATH, "/oauth/callback"}
LOCAL_GATEWAY_URLS = {"http://localhost:8000", "http://127.0.0.1:8000"}


def _public_url_for_request(request: Request) -> str:
    configured = [
        u.strip().rstrip("/") for u in config.OAUTH_PUBLIC_URL.split(",") if u.strip()
    ]
    primary = configured[0] if configured else "http://localhost:8000"
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").split(",")[0].strip().lower()
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip().lower()
    if proto and host:
        candidate = f"{proto}://{host}".rstrip("/")
        allowed = {u.lower() for u in configured} | LOCAL_GATEWAY_URLS
        if candidate in allowed:
            return candidate
    return primary


def _check_redirect(uri: str) -> None:
    parsed = urlsplit(uri)
    if parsed.scheme in {"exp", "exps"}:
        if (not parsed.netloc or parsed.path not in EXPO_CALLBACK_PATHS or parsed.query
                or parsed.fragment or parsed.username or parsed.password):
            raise ApiError("SSO_INVALID_REDIRECT", "The app callback URL is not allowed.")
        return
    valid_scheme = (parsed.scheme == "https" or
                    (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}) or
                    parsed.scheme == "wildnote")
    if (uri not in config.OAUTH_REDIRECT_URIS or not valid_scheme or not parsed.netloc
            or parsed.query or parsed.fragment or parsed.username or parsed.password):
        raise ApiError("SSO_INVALID_REDIRECT", "The app callback URL is not allowed.")


def _customer(user: User | None) -> User:
    if user is None or not user.is_active:
        raise ApiError("ACCOUNT_DISABLED", "This account is inactive.", 403)
    if not user.is_verified:
        raise ApiError("EMAIL_NOT_VERIFIED", "Please verify your email first.", 403)
    if ROLE_CUSTOMER not in {role.code for role in user.roles}:
        raise ApiError("FORBIDDEN", "Use the admin sign-in page for this account.", 403)
    return user


def _resolve_user(db: Session, provider: str, identity: oauth.Identity) -> User:
    account = db.scalar(select(OAuthAccount).where(
        OAuthAccount.provider == provider, OAuthAccount.provider_subject == identity.subject,
    ))
    if account:
        return _customer(db.get(User, account.user_id))
    # Email equality alone must not link a provider to an existing account.
    if db.scalar(select(User.id).where(User.email == identity.email)):
        raise ApiError("SSO_ACCOUNT_EXISTS", "This email already has an account. Use your original sign-in method.", 409)
    role = db.scalar(select(Role).where(Role.code == ROLE_CUSTOMER))
    if role is None:
        raise ApiError("SSO_NOT_CONFIGURED", "The customer role has not been initialized.", 503)
    user = User(email=identity.email, display_name=identity.name, avatar_url=identity.avatar,
                password_hash=hash_password(secrets.token_urlsafe(48)),
                is_active=True, is_verified=True)
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.add(OAuthAccount(user_id=user.id, provider=provider, provider_subject=identity.subject))
    db.flush()
    db.refresh(user)
    return user


@router.get("/providers")
def providers(response: Response):
    response.headers.update(PRIVATE_HEADERS)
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
    _check_redirect(redirect_uri)
    public_url = _public_url_for_request(request)
    server_state, browser_secret = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    destination = oauth.authorization_url(provider, server_state, nonce, verifier, public_url)
    db.add(OAuthLogin(
        state_hash=hash_opaque_token(server_state), provider=provider, redirect_uri=redirect_uri,
        client_state=state, code_challenge=code_challenge,
        browser_hash=hash_opaque_token(browser_secret), nonce=nonce, provider_verifier=verifier,
        expires_at=_now() + timedelta(minutes=10),
    ))
    db.commit()
    response = RedirectResponse(destination, status_code=302, headers=PRIVATE_HEADERS)
    response.set_cookie(_cookie_name(server_state), browser_secret, max_age=600,
                        httponly=True, samesite="lax", path=COOKIE_PATH,
                        secure=public_url.startswith("https://"))
    return response


@router.get("/{provider}/callback")
def callback(
    provider: Provider, request: Request,
    state: str = Query(min_length=16, max_length=256),
    code: str | None = Query(default=None, max_length=4096),
    error: str | None = Query(default=None, max_length=256),
    db: Session = Depends(get_db),
):
    state_hash = hash_opaque_token(state)
    attempt = db.get(OAuthLogin, state_hash)
    cookie = request.cookies.get(_cookie_name(state), "")
    if (attempt is None or attempt.provider != provider or not cookie or
            not hmac.compare_digest(attempt.browser_hash, hash_opaque_token(cookie))):
        raise ApiError("SSO_INVALID_STATE", "This sign-in session is invalid. Start again.")
    _check_redirect(attempt.redirect_uri)
    claimed = db.execute(update(OAuthLogin).where(
        OAuthLogin.state_hash == state_hash, OAuthLogin.callback_used_at.is_(None),
        OAuthLogin.expires_at > _now(),
    ).values(callback_used_at=_now()), execution_options={"synchronize_session": False})
    if claimed.rowcount != 1:
        db.rollback()
        raise ApiError("SSO_INVALID_STATE", "This sign-in session expired or was already used.")
    # Commit before contacting the provider so parallel callbacks cannot replay it.
    db.commit()
    public_url = _public_url_for_request(request)
    params = {"state": attempt.client_state}
    try:
        if error:
            raise ApiError("SSO_CANCELLED", "Sign-in was cancelled.")
        if not code:
            raise ApiError("SSO_INVALID_IDENTITY", "The provider did not return a sign-in code.")
        identity = oauth.fetch_identity(provider, code, attempt.nonce, attempt.provider_verifier, public_url)
        user = _resolve_user(db, provider, identity)
        login_code = secrets.token_urlsafe(32)
        attempt.user_id = user.id
        attempt.code_hash = hash_opaque_token(login_code)
        attempt.expires_at = _now() + timedelta(seconds=60)
        db.commit()
        params["code"] = login_code
    except IntegrityError:
        db.rollback()
        params["error"] = "SSO_ACCOUNT_EXISTS"
    except ApiError as exc:
        db.rollback()
        params["error"] = exc.code
    response = RedirectResponse(f"{attempt.redirect_uri}?{urlencode(params)}", status_code=302,
                                headers=PRIVATE_HEADERS)
    response.delete_cookie(_cookie_name(state), path=COOKIE_PATH)
    return response


class ExchangeRequest(BaseModel):
    code: str = Field(min_length=32, max_length=128)
    codeVerifier: str = Field(min_length=43, max_length=128, pattern=r"^[A-Za-z0-9._~-]+$")
    redirectUri: str = Field(max_length=2048)


@router.post("/exchange", response_model=AuthSessionResponse)
def exchange(body: ExchangeRequest, response: Response, db: Session = Depends(get_db)):
    response.headers.update(PRIVATE_HEADERS)
    _check_redirect(body.redirectUri)
    attempt = db.scalar(select(OAuthLogin).where(OAuthLogin.code_hash == hash_opaque_token(body.code)))
    if (attempt is None or attempt.redirect_uri != body.redirectUri or not attempt.user_id or
            not hmac.compare_digest(attempt.code_challenge, oauth.pkce_challenge(body.codeVerifier))):
        raise ApiError("SSO_INVALID_CODE", "This sign-in code is invalid. Start again.")
    consumed = db.execute(update(OAuthLogin).where(
        OAuthLogin.state_hash == attempt.state_hash, OAuthLogin.exchanged_at.is_(None),
        OAuthLogin.expires_at > _now(), OAuthLogin.callback_used_at.is_not(None),
    ).values(exchanged_at=_now()), execution_options={"synchronize_session": False})
    if consumed.rowcount != 1:
        db.rollback()
        raise ApiError("SSO_INVALID_CODE", "This sign-in code expired or was already used.")
    user = _customer(db.get(User, attempt.user_id))
    tokens = _issue_token_pair(db, user)
    result = AuthSessionResponse(user=user_payload(user), tokens=tokens)
    db.commit()
    return result
