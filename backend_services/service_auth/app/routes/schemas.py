# Microservice Module: schemas.py
"""Request/response schemas — field names are camelCase to match the
mobile client contract exactly (frontend ``types/auth.ts``)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Union

from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, field_validator

from app.core.errors import ERROR_PASSWORD_TOO_WEAK, ApiError

OtpPurpose = Literal["signup", "reset", "delete"]

PASSWORD_MIN_LENGTH = 8
_EMAIL_TYPE_ADAPTER = TypeAdapter(EmailStr)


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


class _OtpEmailMixin(BaseModel):
    """OTP-flow emails: like LoginRequest, accept the bootstrap identifier and
    local dev addresses (`.local`, `localhost`) that strict EmailStr rejects."""

    @field_validator("email", check_fields=False)
    @classmethod
    def _normalize_otp_email(cls, value: str) -> str:
        import re as _re

        from app import config as _config

        normalized = value.strip().lower()
        if normalized == "admin":
            return str(_config.BOOTSTRAP_ADMIN_EMAIL or normalized)
        try:
            return str(_EMAIL_TYPE_ADAPTER.validate_python(normalized))
        except Exception:
            if _re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z0-9-]+", normalized):
                return normalized
            raise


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


class LoginRequest(BaseModel):
    # The bootstrap Super Admin may sign in with the configured local username.
    email: str
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_login_identifier(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized in ("admin", "the_admin"):
            return normalized
        from app import config

        if normalized == config.BOOTSTRAP_ADMIN_EMAIL:
            return normalized
        return str(_EMAIL_TYPE_ADAPTER.validate_python(normalized))


def normalize_admin_username(value: str) -> str:
    import re

    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,49}", value):
        raise ValueError("Username must be 3-50 characters: letters, numbers, dot, underscore or hyphen")
    return value


class AdminLoginRequest(BaseModel):
    username: str
    password: str = Field(min_length=1, max_length=128)

    _normalize_username = field_validator("username")(normalize_admin_username)


class VerifyOtpRequest(_OtpEmailMixin):
    email: str
    otp: str = Field(pattern=r"^\d{6}$")
    purpose: OtpPurpose


class ResendOtpRequest(_OtpEmailMixin):
    email: str
    purpose: OtpPurpose


class ForgotPasswordRequest(_OtpEmailMixin):
    email: str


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
    phone: str | None = Field(default=None, max_length=30)
    location: str | None = Field(default=None, max_length=255)

    @field_validator("displayName")
    @classmethod
    def _trim_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("displayName must not be empty")
        return trimmed

    @field_validator("phone", "location")
    @classmethod
    def _trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class AdminUserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    displayName: str | None = Field(default=None, min_length=1, max_length=150)
    avatarUrl: str | None = None

    _trim_display_name = field_validator("displayName")(
        ProfileUpdateRequest._trim_display_name.__func__
    )


class DeleteAccountRequest(BaseModel):
    deletionToken: str = Field(min_length=1)


# ---------- Responses ----------


class UserResponse(BaseModel):
    id: str
    email: str
    displayName: str
    role: str
    emailVerified: bool
    avatarUrl: str | None = None
    phone: str | None = None
    location: str | None = None


class AdminUserResponse(UserResponse):
    username: str | None = None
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


class VerifyOtpDeleteResult(BaseModel):
    kind: Literal["delete"] = "delete"
    deletionToken: str


VerifyOtpResult = Union[VerifyOtpSessionResult, VerifyOtpResetResult, VerifyOtpDeleteResult]
