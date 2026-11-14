# Microservice Module: otp_generation.py
"""OTP code generation (mind-map: Register & Verify OTP → core/otp_generation.py).

The routes layer calls ``generate_otp`` to mint a fresh code and
``hash_otp`` to persist only a digest; verification re-hashes the candidate
code and compares with ``hmac.compare_digest`` in ``routes/auth.py``.
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: hashlib.
import hashlib
# Nạp thành phần cần dùng: secrets.
import secrets

# Nạp thành phần cần dùng: config.
from app import config


# Định nghĩa hàm generate_otp và các bước xử lý của hàm.
def generate_otp(length: int | None = None) -> str:
    """Random numeric OTP (default length: ``config.OTP_LENGTH`` digits)."""
    # Gán giá trị cho digits.
    digits = length or config.OTP_LENGTH
    # Trả kết quả cho nơi gọi hàm.
    return "".join(secrets.choice("0123456789") for _ in range(digits))


# Định nghĩa hàm hash_otp và các bước xử lý của hàm.
def hash_otp(email: str, purpose: str, code: str) -> str:
    """OTP digest bound to (email, purpose) so hashes are not cross-usable."""
    # Gán giá trị cho material.
    material = f"{email.lower().strip()}:{purpose}:{code}"
    # Trả kết quả cho nơi gọi hàm.
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
