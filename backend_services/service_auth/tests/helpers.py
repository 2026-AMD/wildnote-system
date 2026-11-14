"""Shared helpers for the test-suite (no side effects — safe to import)."""
# Nạp thành phần cần dùng: outbox.
from app.core.email_sender import outbox
# Nạp thành phần cần dùng: TestClient.
from fastapi.testclient import TestClient

# Nạp thành phần cần dùng: app.
from app.main import app


# Định nghĩa hàm unique_email và các bước xử lý của hàm.
def unique_email() -> str:
    # Nạp thành phần cần dùng: uuid.
    import uuid

    # Trả kết quả cho nơi gọi hàm.
    return f"tester-{uuid.uuid4().hex[:8]}@wildnote.app"


# Định nghĩa hàm register_user và các bước xử lý của hàm.
def register_user(client: TestClient, email=None, password="Password1!"):
    """Register and return (email, password)."""
    # Gán giá trị cho email.
    email = email or unique_email()
    # Gán giá trị cho response.
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "displayName": "Test User"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 201, response.text
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.json()["userId"]
    # Trả kết quả cho nơi gọi hàm.
    return email, password


# Định nghĩa hàm read_last_otp và các bước xử lý của hàm.
def read_last_otp() -> str:
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert outbox, "expected an OTP email in the dev outbox"
    # Trả kết quả cho nơi gọi hàm.
    return outbox[-1].code


# Định nghĩa hàm register_and_verify và các bước xử lý của hàm.
def register_and_verify(client, email=None, password="Password1!"):
    """Full signup flow → returns the AuthSession dict."""
    # Gán giá trị cho (email, password).
    email, password = register_user(client, email, password)
    # Gán giá trị cho response.
    response = client.post(
        "/auth/verify-otp",
        json={"email": email, "otp": read_last_otp(), "purpose": "signup"},
    )
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200, response.text
    # Gán giá trị cho data.
    data = response.json()
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert data["kind"] == "session"
    # Trả kết quả cho nơi gọi hàm.
    return data["session"]


# Định nghĩa hàm login và các bước xử lý của hàm.
def login(client, email, password):
    # Gán giá trị cho response.
    response = client.post("/auth/login", json={"email": email, "password": password})
    # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
    assert response.status_code == 200, response.text
    # Trả kết quả cho nơi gọi hàm.
    return response.json()


# Định nghĩa hàm backdate_user và các bước xử lý của hàm.
def backdate_user(email: str, days: int = 30) -> None:
    """Push a user's created_at into the past (bypass sign-out cooldown)."""
    # Nạp thành phần cần dùng: datetime, timedelta, timezone.
    from datetime import datetime, timedelta, timezone

    # Nạp thành phần cần dùng: select.
    from sqlalchemy import select

    # Nạp thành phần cần dùng: SessionLocal.
    from app.db.database import SessionLocal
    # Nạp thành phần cần dùng: User.
    from app.db.models_user import User

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gán giá trị cho user.
        user = db.scalar(select(User).where(User.email == email))
        # Kiểm tra điều kiện bắt buộc trước khi tiếp tục.
        assert user is not None
        # Gán giá trị cho user.created_at.
        user.created_at = datetime.now(timezone.utc) - timedelta(days=days)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
