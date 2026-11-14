# Microservice Module: security.py
"""Password hashing and opaque token helpers.

Mind-map: Register/Login → "mật khẩu hash qua security.py". JWT handling
lives in ``core/jwt_handler.py``; OTP codes in ``core/otp_generation.py``.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: hashlib.
import hashlib
# Nạp thành phần cần dùng: secrets.
import secrets

# Nạp thành phần cần dùng: PasswordHash.
from pwdlib import PasswordHash

# Password hashing using Argon2
password_hash = PasswordHash.recommended()


# Định nghĩa hàm hash_password và các bước xử lý của hàm.
def hash_password(password: str) -> str:
    """Hash a plain-text password before saving it to the database."""
    # Trả kết quả cho nơi gọi hàm.
    return password_hash.hash(password)


# Định nghĩa hàm verify_password và các bước xử lý của hàm.
def verify_password(password: str, hashed_password: str | None) -> bool:
    """Check a password against its stored hash."""
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not hashed_password:
        # Trả kết quả cho nơi gọi hàm.
        return False
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Trả kết quả cho nơi gọi hàm.
        return password_hash.verify(password, hashed_password)
    except Exception:
        # Trả kết quả cho nơi gọi hàm.
        return False


# ---------- Opaque tokens (refresh / password-reset) ----------


# Định nghĩa hàm generate_opaque_token và các bước xử lý của hàm.
def generate_opaque_token() -> str:
    """Random URL-safe secret handed to the client exactly once."""
    # Trả kết quả cho nơi gọi hàm.
    return secrets.token_urlsafe(42)


# Định nghĩa hàm hash_opaque_token và các bước xử lý của hàm.
def hash_opaque_token(token: str) -> str:
    """SHA-256 digest stored in the database; the raw token is never saved."""
    # Trả kết quả cho nơi gọi hàm.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
