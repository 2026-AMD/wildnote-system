# Microservice Module: otp_generation.py
"""OTP code generation (mind-map: Register & Verify OTP → core/otp_generation.py).

The routes layer calls ``generate_otp`` to mint a fresh code and
``hash_otp`` to persist only a digest; verification re-hashes the candidate
code and compares with ``hmac.compare_digest`` in ``routes/auth.py``.
"""
from __future__ import annotations

import hashlib
import secrets

from app import config


def generate_otp(length: int | None = None) -> str:
    """Random numeric OTP (default length: ``config.OTP_LENGTH`` digits)."""
    digits = length or config.OTP_LENGTH
    return "".join(secrets.choice("0123456789") for _ in range(digits))


def hash_otp(email: str, purpose: str, code: str) -> str:
    """OTP digest bound to (email, purpose) so hashes are not cross-usable."""
    material = f"{email.lower().strip()}:{purpose}:{code}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
