"""Shared helpers for the test-suite (no side effects — safe to import)."""
from app.core.email_sender import outbox
from fastapi.testclient import TestClient

from app.main import app


def unique_email() -> str:
    import uuid

    return f"tester-{uuid.uuid4().hex[:8]}@wildnote.app"


def register_user(client: TestClient, email=None, password="Password1!"):
    """Register and return (email, password)."""
    email = email or unique_email()
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "displayName": "Test User"},
    )
    assert response.status_code == 201, response.text
    assert response.json()["userId"]
    return email, password


def read_last_otp() -> str:
    assert outbox, "expected an OTP email in the dev outbox"
    return outbox[-1].code


def register_and_verify(client, email=None, password="Password1!"):
    """Full signup flow → returns the AuthSession dict."""
    email, password = register_user(client, email, password)
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "signup"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["kind"] == "session"
    return data["session"]


def login(client, email, password):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def backdate_user(email: str, days: int = 30) -> None:
    """Push a user's created_at into the past (bypass sign-out cooldown)."""
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from app.db.database import SessionLocal
    from app.db.models_user import User

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        assert user is not None
        user.created_at = datetime.now(timezone.utc) - timedelta(days=days)
        db.commit()
