"""Google OIDC and Facebook OAuth code exchange. Provider tokens stay on the server."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import time
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
from jose import JWTError, jwt
from pydantic import EmailStr, TypeAdapter, ValidationError

from app import config
from app.core.errors import ApiError

PROVIDERS = ("google", "facebook")


@dataclass(frozen=True)
class Identity:
    subject: str
    email: str
    name: str
    avatar: str | None = None


def pkce_challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


def configured(provider: str) -> bool:
    if provider == "google":
        return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)
    if provider == "facebook":
        return bool(config.FACEBOOK_APP_ID and config.FACEBOOK_APP_SECRET
                    and re.fullmatch(r"v\d+\.\d+", config.FACEBOOK_GRAPH_VERSION))
    return False


def callback_uri(provider: str, public_url: str | None = None) -> str:
    base = (public_url or config.OAUTH_PUBLIC_URL).rstrip("/")
    return f"{base}/auth/oauth/{provider}/callback"


def authorization_url(
    provider: str, state: str, nonce: str, verifier: str, public_url: str | None = None
) -> str:
    if not configured(provider):
        raise ApiError("SSO_NOT_CONFIGURED", "This sign-in provider is not configured yet.", 503)
    params = {"redirect_uri": callback_uri(provider, public_url), "state": state, "response_type": "code"}
    if provider == "google":
        endpoint = "https://accounts.google.com/o/oauth2/v2/auth"
        params.update(client_id=config.GOOGLE_CLIENT_ID, scope="openid email profile",
                      nonce=nonce, code_challenge=pkce_challenge(verifier),
                      code_challenge_method="S256")
    else:
        endpoint = f"https://www.facebook.com/{config.FACEBOOK_GRAPH_VERSION}/dialog/oauth"
        params.update(client_id=config.FACEBOOK_APP_ID, scope="email,public_profile")
    return f"{endpoint}?{urlencode(params)}"


def _json(response: httpx.Response) -> dict:
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Invalid provider response")
    return data


def fetch_identity(
    provider: str, code: str, nonce: str, verifier: str, public_url: str | None = None
) -> Identity:
    if not configured(provider):
        raise ApiError("SSO_NOT_CONFIGURED", "This sign-in provider is not configured yet.", 503)
    try:
        with httpx.Client(timeout=10.0, follow_redirects=False) as client:
            if provider == "google":
                tokens = _json(client.post("https://oauth2.googleapis.com/token", data={
                    "code": code, "client_id": config.GOOGLE_CLIENT_ID,
                    "client_secret": config.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": callback_uri(provider, public_url), "grant_type": "authorization_code",
                    "code_verifier": verifier,
                }))
                keys = _json(client.get("https://www.googleapis.com/oauth2/v3/certs"))
                claims = jwt.decode(
                    tokens["id_token"], keys, algorithms=["RS256"],
                    audience=config.GOOGLE_CLIENT_ID,
                    issuer=["https://accounts.google.com", "accounts.google.com"],
                    access_token=tokens.get("access_token"),
                    options={"require_exp": True, "require_iat": True, "require_aud": True,
                             "require_iss": True, "require_sub": True},
                )
                if (not hmac.compare_digest(str(claims.get("nonce", "")), nonce)
                        or claims.get("azp", config.GOOGLE_CLIENT_ID) != config.GOOGLE_CLIENT_ID
                        or claims.get("email_verified") is not True):
                    raise ValueError("Invalid Google claims")
                subject, email = claims["sub"], claims.get("email")
                name, avatar = claims.get("name"), claims.get("picture")
            else:
                base = f"https://graph.facebook.com/{config.FACEBOOK_GRAPH_VERSION}"
                tokens = _json(client.post(f"{base}/oauth/access_token", data={
                    "client_id": config.FACEBOOK_APP_ID, "client_secret": config.FACEBOOK_APP_SECRET,
                    "redirect_uri": callback_uri(provider, public_url), "code": code,
                }))
                access = tokens["access_token"]
                debug = _json(client.get(f"{base}/debug_token", params={"input_token": access},
                    headers={"Authorization": f"Bearer {config.FACEBOOK_APP_ID}|{config.FACEBOOK_APP_SECRET}"}
                ))["data"]
                if (debug.get("is_valid") is not True or debug.get("type") != "USER"
                        or str(debug.get("app_id")) != config.FACEBOOK_APP_ID
                        or not debug.get("user_id")
                        or float(debug.get("expires_at", 0)) <= time.time()
                        or (debug.get("data_access_expires_at")
                            and float(debug["data_access_expires_at"]) <= time.time())):
                    raise ValueError("Invalid Facebook token")
                proof = hmac.new(config.FACEBOOK_APP_SECRET.encode(), access.encode(), hashlib.sha256).hexdigest()
                profile = _json(client.get(f"{base}/me", params={
                    "fields": "id,name,email,picture", "appsecret_proof": proof,
                }, headers={"Authorization": f"Bearer {access}"}))
                if str(profile.get("id")) != str(debug["user_id"]):
                    raise ValueError("Facebook subject mismatch")
                subject, email = profile["id"], profile.get("email")
                name = profile.get("name")
                avatar = (profile.get("picture") or {}).get("data", {}).get("url")
            if not email:
                raise ApiError("SSO_EMAIL_REQUIRED", "Allow email access or sign up with your email address.")
            email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
            if not isinstance(subject, str) or not 1 <= len(subject) <= 255:
                raise ValueError("Invalid subject")
            return Identity(subject, email, str(name or email.split("@")[0])[:150],
                            avatar if isinstance(avatar, str) and avatar.startswith("https://") else None)
    except httpx.TimeoutException:
        raise ApiError("SSO_PROVIDER_UNAVAILABLE", "The sign-in provider timed out. Please try again.", 502) from None
    except (httpx.HTTPError, JWTError, ValueError, KeyError, TypeError, AttributeError, ValidationError):
        # Do not expose provider responses, codes, tokens, or client secrets.
        raise ApiError("SSO_INVALID_IDENTITY", "Could not verify this sign-in. Please try again.") from None
