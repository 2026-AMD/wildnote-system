# tests/test_security.py
# Unit test hashing Argon2 và xác minh JWT (không cần database).

import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.security import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
    TokenError,
    create_access_token,
    decode_access_token,
    get_token_subject,
    hash_password,
    verify_password,
)
from app.database import settings


def test_hash_password_uses_argon2():
    hashed = hash_password("Correct-Horse-123!")
    assert hashed != "Correct-Horse-123!"
    assert hashed.startswith("$argon2")


def test_verify_password_roundtrip():
    hashed = hash_password("Correct-Horse-123!")
    assert verify_password("Correct-Horse-123!", hashed) is True
    assert verify_password("sai-mat-khau", hashed) is False


def test_verify_password_without_hash():
    assert verify_password("bat-ky", None) is False


def test_create_and_decode_access_token():
    user_id = uuid.uuid4()
    token = create_access_token(user_id)
    payload = decode_access_token(token)
    assert get_token_subject(payload) == user_id
    assert payload["type"] == "access"
    assert payload["iss"] == JWT_ISSUER
    assert payload["aud"] == JWT_AUDIENCE


def _signed(payload: dict, key: str | None = None) -> str:
    return jwt.encode(
        payload,
        key or settings.jwt_secret_key,
        algorithm=JWT_ALGORITHM,
    )


def _base_payload(**overrides) -> dict:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(uuid.uuid4()),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": str(uuid.uuid4()),
    }
    payload.update(overrides)
    return payload


def test_expired_token_rejected():
    now = datetime.now(timezone.utc)
    token = _signed(_base_payload(
        iat=now - timedelta(hours=1),
        exp=now - timedelta(minutes=5),
    ))
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_tampered_token_rejected():
    token = create_access_token(uuid.uuid4())
    # Đổi chữ ký cuối token
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    with pytest.raises(TokenError):
        decode_access_token(tampered)


def test_token_signed_with_wrong_key_rejected():
    token = _signed(_base_payload(), key="secret-khac-hoan-toan")
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_wrong_issuer_rejected():
    token = _signed(_base_payload(iss="issuer-lua-dao"))
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_wrong_audience_rejected():
    token = _signed(_base_payload(aud="ung-dung-khac"))
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_wrong_token_type_rejected():
    token = _signed(_base_payload(type="refresh"))
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_missing_required_claim_rejected():
    payload = _base_payload()
    del payload["sub"]
    token = _signed(payload)
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_get_token_subject_invalid():
    with pytest.raises(TokenError):
        get_token_subject({"sub": "khong-phai-uuid"})
    with pytest.raises(TokenError):
        get_token_subject({})
