# Microservice Module: schemas.py
"""Request/response schemas — field names are camelCase to match the
mobile client contract exactly (frontend ``types/auth.ts``)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Union

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.errors import ERROR_PASSWORD_TOO_WEAK, ApiError

OtpPurpose = Literal["signup", "reset"]

PASSWORD_MIN_LENGTH = 8


def validate_password_policy(password: str) -> str:
    """Mirror the frontend PasswordRules: >=8 chars, at least one letter
    and one number."""
    has_letter = any(character.isalpha() for character in password)
    has_digit = any(character.isdigit() for character in password)
    if len(password) < PASSWORD_MIN_LENGTH or not has_letter or not has_digit:
        raise ApiError(
            ERROR_PASSWORD_TOO_WEAK,
            "Password must be at least 8 characters and contain both a "
            "letter and a number.",
            status_code=422,
        )
    return password


class _EmailNormalizeMixin(BaseModel):
    @field_validator("email", check_fields=False)
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


# ---------- Requests ----------


class RegisterRequest(_EmailNormalizeMixin):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    displayName: str = Field(min_length=1, max_length=150)

    @field_validator("displayName")
    @classmethod
    def _trim_display_name(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("displayName must not be empty")
        return trimmed


class LoginRequest(_EmailNormalizeMixin):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class VerifyOtpRequest(_EmailNormalizeMixin):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")
    purpose: OtpPurpose


class ResendOtpRequest(_EmailNormalizeMixin):
    email: EmailStr
    purpose: OtpPurpose


class ForgotPasswordRequest(_EmailNormalizeMixin):
    email: EmailStr


class RefreshRequest(BaseModel):
    refreshToken: str = Field(min_length=1)


class LogoutRequest(BaseModel):
    refreshToken: str = Field(min_length=1)
    # The client declares its platform; the sign-out cooldown is a
    # web-only anti-abuse guard (cookie churn). Mobile (or a missing
    # value) signs out freely.
    platform: Literal["web", "mobile"] | None = None


class ResetPasswordRequest(BaseModel):
    resetToken: str = Field(min_length=1)
    newPassword: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    displayName: str | None = Field(default=None, min_length=1, max_length=150)
    avatarUrl: str | None = None


class AdminUserUpdateRequest(BaseModel):
    displayName: str | None = Field(default=None, min_length=1, max_length=150)
    avatarUrl: str | None = None
    isActive: bool | None = None
    isVerified: bool | None = None


# ---------- Responses ----------


class UserResponse(BaseModel):
    id: str
    email: str
    displayName: str
    role: str
    emailVerified: bool


class AdminUserResponse(UserResponse):
    isActive: bool
    createdAt: datetime
    updatedAt: datetime


class TokenPairResponse(BaseModel):
    accessToken: str
    refreshToken: str
    expiresIn: int


class AuthSessionResponse(BaseModel):
    user: UserResponse
    tokens: TokenPairResponse


class RegisterResponse(BaseModel):
    userId: str


class VerifyOtpSessionResult(BaseModel):
    kind: Literal["session"] = "session"
    session: AuthSessionResponse


class VerifyOtpResetResult(BaseModel):
    kind: Literal["reset"] = "reset"
    resetToken: str


VerifyOtpResult = Union[VerifyOtpSessionResult, VerifyOtpResetResult]
