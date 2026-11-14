"""Google OIDC and Facebook OAuth code exchange. Provider tokens stay on the server."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: base64.
import base64
# Nạp thành phần cần dùng: hashlib.
import hashlib
# Nạp thành phần cần dùng: hmac.
import hmac
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: time.
import time
# Nạp thành phần cần dùng: dataclass.
from dataclasses import dataclass
# Nạp thành phần cần dùng: urlencode.
from urllib.parse import urlencode

# Nạp thành phần cần dùng: httpx.
import httpx
# Nạp thành phần cần dùng: JWTError, jwt.
from jose import JWTError, jwt
# Nạp thành phần cần dùng: EmailStr, TypeAdapter, ValidationError.
from pydantic import EmailStr, TypeAdapter, ValidationError

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: ApiError.
from app.core.errors import ApiError

# Gán giá trị cho PROVIDERS.
PROVIDERS = ("google", "facebook")


@dataclass(frozen=True)
class Identity:
    # Gán giá trị cho subject.
    subject: str
    # Gán giá trị cho email.
    email: str
    # Gán giá trị cho name.
    name: str
    # Gán giá trị cho avatar.
    avatar: str | None = None


# Định nghĩa hàm pkce_challenge và các bước xử lý của hàm.
def pkce_challenge(verifier: str) -> str:
    # Trả kết quả cho nơi gọi hàm.
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


# Định nghĩa hàm configured và các bước xử lý của hàm.
def configured(provider: str) -> bool:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if provider == "google":
        # Trả kết quả cho nơi gọi hàm.
        return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if provider == "facebook":
        # Trả kết quả cho nơi gọi hàm.
        return bool(config.FACEBOOK_APP_ID and config.FACEBOOK_APP_SECRET
                    and re.fullmatch(r"v\d+\.\d+", config.FACEBOOK_GRAPH_VERSION))
    # Trả kết quả cho nơi gọi hàm.
    return False


# Định nghĩa hàm callback_uri và các bước xử lý của hàm.
def callback_uri(provider: str, public_url: str | None = None) -> str:
    # Gán giá trị cho base.
    base = (public_url or config.OAUTH_PUBLIC_URL).rstrip("/")
    # Trả kết quả cho nơi gọi hàm.
    return f"{base}/auth/oauth/{provider}/callback"


# Định nghĩa hàm authorization_url và các bước xử lý của hàm.
def authorization_url(
    provider: str, state: str, nonce: str, verifier: str, public_url: str | None = None
) -> str:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not configured(provider):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_NOT_CONFIGURED", "This sign-in provider is not configured yet.", 503)
    # Gán giá trị cho params.
    params = {"redirect_uri": callback_uri(provider, public_url), "state": state, "response_type": "code"}
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if provider == "google":
        # Gán giá trị cho endpoint.
        endpoint = "https://accounts.google.com/o/oauth2/v2/auth"
        # Gọi params.update để thực hiện bước xử lý.
        params.update(client_id=config.GOOGLE_CLIENT_ID, scope="openid email profile",
                      nonce=nonce, code_challenge=pkce_challenge(verifier),
                      code_challenge_method="S256")
    else:
        # Gán giá trị cho endpoint.
        endpoint = f"https://www.facebook.com/{config.FACEBOOK_GRAPH_VERSION}/dialog/oauth"
        # Gọi params.update để thực hiện bước xử lý.
        params.update(client_id=config.FACEBOOK_APP_ID, scope="email,public_profile")
    # Trả kết quả cho nơi gọi hàm.
    return f"{endpoint}?{urlencode(params)}"


# Định nghĩa hàm _json và các bước xử lý của hàm.
def _json(response: httpx.Response) -> dict:
    # Gọi response.raise_for_status để thực hiện bước xử lý.
    response.raise_for_status()
    # Gán giá trị cho data.
    data = response.json()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not isinstance(data, dict) or data.get("error"):
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("Invalid provider response")
    # Trả kết quả cho nơi gọi hàm.
    return data


# Định nghĩa hàm fetch_identity và các bước xử lý của hàm.
def fetch_identity(
    provider: str, code: str, nonce: str, verifier: str, public_url: str | None = None
) -> Identity:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not configured(provider):
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_NOT_CONFIGURED", "This sign-in provider is not configured yet.", 503)
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with httpx.Client(timeout=10.0, follow_redirects=False) as client:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if provider == "google":
                # Gán giá trị cho tokens.
                tokens = _json(client.post("https://oauth2.googleapis.com/token", data={
                    "code": code, "client_id": config.GOOGLE_CLIENT_ID,
                    "client_secret": config.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": callback_uri(provider, public_url), "grant_type": "authorization_code",
                    "code_verifier": verifier,
                }))
                # Gán giá trị cho keys.
                keys = _json(client.get("https://www.googleapis.com/oauth2/v3/certs"))
                # Gán giá trị cho claims.
                claims = jwt.decode(
                    tokens["id_token"], keys, algorithms=["RS256"],
                    audience=config.GOOGLE_CLIENT_ID,
                    issuer=["https://accounts.google.com", "accounts.google.com"],
                    access_token=tokens.get("access_token"),
                    options={"require_exp": True, "require_iat": True, "require_aud": True,
                             "require_iss": True, "require_sub": True},
                )
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if (not hmac.compare_digest(str(claims.get("nonce", "")), nonce)
                        or claims.get("azp", config.GOOGLE_CLIENT_ID) != config.GOOGLE_CLIENT_ID
                        or claims.get("email_verified") is not True):
                    # Báo lỗi để nơi gọi xử lý.
                    raise ValueError("Invalid Google claims")
                # Gán giá trị cho (subject, email).
                subject, email = claims["sub"], claims.get("email")
                # Gán giá trị cho (name, avatar).
                name, avatar = claims.get("name"), claims.get("picture")
            else:
                # Gán giá trị cho base.
                base = f"https://graph.facebook.com/{config.FACEBOOK_GRAPH_VERSION}"
                # Gán giá trị cho tokens.
                tokens = _json(client.post(f"{base}/oauth/access_token", data={
                    "client_id": config.FACEBOOK_APP_ID, "client_secret": config.FACEBOOK_APP_SECRET,
                    "redirect_uri": callback_uri(provider, public_url), "code": code,
                }))
                # Gán giá trị cho access.
                access = tokens["access_token"]
                # Gán giá trị cho debug.
                debug = _json(client.get(f"{base}/debug_token", params={"input_token": access},
                    headers={"Authorization": f"Bearer {config.FACEBOOK_APP_ID}|{config.FACEBOOK_APP_SECRET}"}
                ))["data"]
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if (debug.get("is_valid") is not True or debug.get("type") != "USER"
                        or str(debug.get("app_id")) != config.FACEBOOK_APP_ID
                        or not debug.get("user_id")
                        or float(debug.get("expires_at", 0)) <= time.time()
                        or (debug.get("data_access_expires_at")
                            and float(debug["data_access_expires_at"]) <= time.time())):
                    # Báo lỗi để nơi gọi xử lý.
                    raise ValueError("Invalid Facebook token")
                # Gán giá trị cho proof.
                proof = hmac.new(config.FACEBOOK_APP_SECRET.encode(), access.encode(), hashlib.sha256).hexdigest()
                # Gán giá trị cho profile.
                profile = _json(client.get(f"{base}/me", params={
                    "fields": "id,name,email,picture", "appsecret_proof": proof,
                }, headers={"Authorization": f"Bearer {access}"}))
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if str(profile.get("id")) != str(debug["user_id"]):
                    # Báo lỗi để nơi gọi xử lý.
                    raise ValueError("Facebook subject mismatch")
                # Gán giá trị cho (subject, email).
                subject, email = profile["id"], profile.get("email")
                # Gán giá trị cho name.
                name = profile.get("name")
                # Gán giá trị cho avatar.
                avatar = (profile.get("picture") or {}).get("data", {}).get("url")
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if not email:
                # Báo lỗi để nơi gọi xử lý.
                raise ApiError("SSO_EMAIL_REQUIRED", "Allow email access or sign up with your email address.")
            # Gán giá trị cho email.
            email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if not isinstance(subject, str) or not 1 <= len(subject) <= 255:
                # Báo lỗi để nơi gọi xử lý.
                raise ValueError("Invalid subject")
            # Trả kết quả cho nơi gọi hàm.
            return Identity(subject, email, str(name or email.split("@")[0])[:150],
                            avatar if isinstance(avatar, str) and avatar.startswith("https://") else None)
    except httpx.TimeoutException:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError("SSO_PROVIDER_UNAVAILABLE", "The sign-in provider timed out. Please try again.", 502) from None
    except (httpx.HTTPError, JWTError, ValueError, KeyError, TypeError, AttributeError, ValidationError):
        # Do not expose provider responses, codes, tokens, or client secrets.
        raise ApiError("SSO_INVALID_IDENTITY", "Could not verify this sign-in. Please try again.") from None
