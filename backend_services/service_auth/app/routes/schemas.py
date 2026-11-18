# Microservice Module: schemas.py
"""Request/response schemas — field names are camelCase to match the
mobile client contract exactly (frontend ``types/auth.ts``)."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Literal, Union.
from typing import Literal, Union

# Nạp thành phần cần dùng: BaseModel, ConfigDict, EmailStr.
from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, field_validator

# Nạp thành phần cần dùng: ERROR_PASSWORD_TOO_WEAK, ApiError.
from app.core.errors import ERROR_PASSWORD_TOO_WEAK, ApiError

# Gán giá trị cho OtpPurpose.
OtpPurpose = Literal["signup", "reset", "delete"]

# Gán giá trị cho PASSWORD_MIN_LENGTH.
PASSWORD_MIN_LENGTH = 8
# Gán giá trị cho _EMAIL_TYPE_ADAPTER.
_EMAIL_TYPE_ADAPTER = TypeAdapter(EmailStr)


# Định nghĩa hàm validate_password_policy và các bước xử lý của hàm.
def validate_password_policy(password: str) -> str:
    """Mirror the frontend PasswordRules: >=8 chars, at least one letter
    and one number."""
    # Gán giá trị cho has_letter.
    has_letter = any(character.isalpha() for character in password)
    # Gán giá trị cho has_digit.
    has_digit = any(character.isdigit() for character in password)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if len(password) < PASSWORD_MIN_LENGTH or not has_letter or not has_digit:
        # Báo lỗi để nơi gọi xử lý.
        raise ApiError(
            ERROR_PASSWORD_TOO_WEAK,
            "Password must be at least 8 characters and contain both a "
            "letter and a number.",
            status_code=422,
        )
    # Trả kết quả cho nơi gọi hàm.
    return password


# Định nghĩa lớp _EmailNormalizeMixin để nhóm dữ liệu và hành vi liên quan.
class _EmailNormalizeMixin(BaseModel):
    @field_validator("email", check_fields=False)
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        # Trả kết quả cho nơi gọi hàm.
        return value.strip().lower()


# Định nghĩa lớp _OtpEmailMixin để nhóm dữ liệu và hành vi liên quan.
class _OtpEmailMixin(BaseModel):
    """OTP-flow emails: like LoginRequest, accept the bootstrap identifier and
    local dev addresses (`.local`, `localhost`) that strict EmailStr rejects."""

    @field_validator("email", check_fields=False)
    @classmethod
    def _normalize_otp_email(cls, value: str) -> str:
        # Nạp thành phần cần dùng: re.
        import re as _re

        # Nạp thành phần cần dùng: config.
        from app import config as _config

        # Gán giá trị cho normalized.
        normalized = value.strip().lower()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if normalized == "admin":
            # Trả kết quả cho nơi gọi hàm.
            return str(_config.BOOTSTRAP_ADMIN_EMAIL or normalized)
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Trả kết quả cho nơi gọi hàm.
            return str(_EMAIL_TYPE_ADAPTER.validate_python(normalized))
        except Exception:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if _re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z0-9-]+", normalized):
                # Trả kết quả cho nơi gọi hàm.
                return normalized
            # Báo lỗi để nơi gọi xử lý.
            raise


# ---------- Requests ----------


# Định nghĩa lớp RegisterRequest để nhóm dữ liệu và hành vi liên quan.
class RegisterRequest(_EmailNormalizeMixin):
    # Gán giá trị cho email.
    email: EmailStr
    # Gán giá trị cho password.
    password: str = Field(min_length=1, max_length=128)
    # Gán giá trị cho displayName.
    displayName: str = Field(min_length=1, max_length=150)

    @field_validator("displayName")
    @classmethod
    def _trim_display_name(cls, value: str) -> str:
        # Gán giá trị cho trimmed.
        trimmed = value.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not trimmed:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError("displayName must not be empty")
        # Trả kết quả cho nơi gọi hàm.
        return trimmed


# Định nghĩa lớp LoginRequest để nhóm dữ liệu và hành vi liên quan.
class LoginRequest(BaseModel):
    # The bootstrap Super Admin may sign in with the configured local username.
    email: str
    # Gán giá trị cho password.
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_login_identifier(cls, value: str) -> str:
        # Gán giá trị cho normalized.
        normalized = value.strip().lower()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if normalized in ("admin", "the_admin"):
            # Trả kết quả cho nơi gọi hàm.
            return normalized
        # Nạp thành phần cần dùng: config.
        from app import config

        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if normalized == config.BOOTSTRAP_ADMIN_EMAIL:
            # Trả kết quả cho nơi gọi hàm.
            return normalized
        # Trả kết quả cho nơi gọi hàm.
        return str(_EMAIL_TYPE_ADAPTER.validate_python(normalized))


# Định nghĩa hàm normalize_admin_username và các bước xử lý của hàm.
def normalize_admin_username(value: str) -> str:
    # Nạp thành phần cần dùng: re.
    import re

    # Gán giá trị cho value.
    value = value.strip().lower()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,49}", value):
        # Báo lỗi để nơi gọi xử lý.
        raise ValueError("Username must be 3-50 characters: letters, numbers, dot, underscore or hyphen")
    # Trả kết quả cho nơi gọi hàm.
    return value


# Định nghĩa hàm normalize_admin_login_identifier và các bước xử lý của hàm.
def normalize_admin_login_identifier(value: str) -> str:
    value = value.strip().lower()
    if "@" in value:
        return value
    return normalize_admin_username(value)


# Định nghĩa lớp AdminLoginRequest để nhóm dữ liệu và hành vi liên quan.
class AdminLoginRequest(BaseModel):
    # Gán giá trị cho username.
    username: str
    # Gán giá trị cho password.
    password: str = Field(min_length=1, max_length=128)

    # Gán giá trị cho _normalize_username.
    _normalize_username = field_validator("username")(normalize_admin_login_identifier)


# Định nghĩa lớp VerifyOtpRequest để nhóm dữ liệu và hành vi liên quan.
class VerifyOtpRequest(_OtpEmailMixin):
    # Gán giá trị cho email.
    email: str
    # Gán giá trị cho otp.
    otp: str = Field(pattern=r"^\d{6}$")
    # Gán giá trị cho purpose.
    purpose: OtpPurpose


# Định nghĩa lớp ResendOtpRequest để nhóm dữ liệu và hành vi liên quan.
class ResendOtpRequest(_OtpEmailMixin):
    # Gán giá trị cho email.
    email: str
    # Gán giá trị cho purpose.
    purpose: OtpPurpose


# Định nghĩa lớp ForgotPasswordRequest để nhóm dữ liệu và hành vi liên quan.
class ForgotPasswordRequest(_OtpEmailMixin):
    # Gán giá trị cho email.
    email: str


# Định nghĩa lớp RefreshRequest để nhóm dữ liệu và hành vi liên quan.
class RefreshRequest(BaseModel):
    # Gán giá trị cho refreshToken.
    refreshToken: str = Field(min_length=1)


# Định nghĩa lớp LogoutRequest để nhóm dữ liệu và hành vi liên quan.
class LogoutRequest(BaseModel):
    # Gán giá trị cho refreshToken.
    refreshToken: str = Field(min_length=1)
    # The client declares its platform; the sign-out cooldown is a
    # web-only anti-abuse guard (cookie churn). Mobile (or a missing
    # value) signs out freely.
    platform: Literal["web", "mobile"] | None = None


# Định nghĩa lớp ResetPasswordRequest để nhóm dữ liệu và hành vi liên quan.
class ResetPasswordRequest(BaseModel):
    # Gán giá trị cho resetToken.
    resetToken: str = Field(min_length=1)
    # Gán giá trị cho newPassword.
    newPassword: str = Field(min_length=1, max_length=128)


# Định nghĩa lớp ProfileUpdateRequest để nhóm dữ liệu và hành vi liên quan.
class ProfileUpdateRequest(BaseModel):
    # Gán giá trị cho displayName.
    displayName: str | None = Field(default=None, min_length=1, max_length=150)
    # Gán giá trị cho avatarUrl.
    avatarUrl: str | None = None
    # Gán giá trị cho phone.
    phone: str | None = Field(default=None, max_length=30)
    # Gán giá trị cho location.
    location: str | None = Field(default=None, max_length=255)

    @field_validator("displayName")
    @classmethod
    def _trim_display_name(cls, value: str | None) -> str | None:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if value is None:
            # Trả kết quả cho nơi gọi hàm.
            return None
        # Gán giá trị cho trimmed.
        trimmed = value.strip()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not trimmed:
            # Báo lỗi để nơi gọi xử lý.
            raise ValueError("displayName must not be empty")
        # Trả kết quả cho nơi gọi hàm.
        return trimmed

    @field_validator("phone", "location")
    @classmethod
    def _trim_optional_text(cls, value: str | None) -> str | None:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if value is None:
            # Trả kết quả cho nơi gọi hàm.
            return None
        # Trả kết quả cho nơi gọi hàm.
        return value.strip() or None


# Định nghĩa lớp AdminUserUpdateRequest để nhóm dữ liệu và hành vi liên quan.
class AdminUserUpdateRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(extra="forbid")

    # Gán giá trị cho displayName.
    displayName: str | None = Field(default=None, min_length=1, max_length=150)
    # Gán giá trị cho avatarUrl.
    avatarUrl: str | None = None

    # Gán giá trị cho _trim_display_name.
    _trim_display_name = field_validator("displayName")(
        ProfileUpdateRequest._trim_display_name.__func__
    )


# Định nghĩa lớp DeleteAccountRequest để nhóm dữ liệu và hành vi liên quan.
class DeleteAccountRequest(BaseModel):
    # Gán giá trị cho deletionToken.
    deletionToken: str = Field(min_length=1)


# ---------- Responses ----------


# Định nghĩa lớp UserResponse để nhóm dữ liệu và hành vi liên quan.
class UserResponse(BaseModel):
    # Gán giá trị cho id.
    id: str
    # Gán giá trị cho email.
    email: str
    # Gán giá trị cho displayName.
    displayName: str
    # Gán giá trị cho role.
    role: str
    # Gán giá trị cho emailVerified.
    emailVerified: bool
    # Gán giá trị cho avatarUrl.
    avatarUrl: str | None = None
    # Gán giá trị cho phone.
    phone: str | None = None
    # Gán giá trị cho location.
    location: str | None = None


# Định nghĩa lớp AdminUserResponse để nhóm dữ liệu và hành vi liên quan.
class AdminUserResponse(UserResponse):
    # Gán giá trị cho username.
    username: str | None = None
    # Gán giá trị cho isActive.
    isActive: bool
    # Gán giá trị cho createdAt.
    createdAt: datetime
    # Gán giá trị cho updatedAt.
    updatedAt: datetime


# Định nghĩa lớp TokenPairResponse để nhóm dữ liệu và hành vi liên quan.
class TokenPairResponse(BaseModel):
    # Gán giá trị cho accessToken.
    accessToken: str
    # Gán giá trị cho refreshToken.
    refreshToken: str
    # Gán giá trị cho expiresIn.
    expiresIn: int


# Định nghĩa lớp AuthSessionResponse để nhóm dữ liệu và hành vi liên quan.
class AuthSessionResponse(BaseModel):
    # Gán giá trị cho user.
    user: UserResponse
    # Gán giá trị cho tokens.
    tokens: TokenPairResponse


# Định nghĩa lớp RegisterResponse để nhóm dữ liệu và hành vi liên quan.
class RegisterResponse(BaseModel):
    # Gán giá trị cho userId.
    userId: str


# Định nghĩa lớp VerifyOtpSessionResult để nhóm dữ liệu và hành vi liên quan.
class VerifyOtpSessionResult(BaseModel):
    # Gán giá trị cho kind.
    kind: Literal["session"] = "session"
    # Gán giá trị cho session.
    session: AuthSessionResponse


# Định nghĩa lớp VerifyOtpResetResult để nhóm dữ liệu và hành vi liên quan.
class VerifyOtpResetResult(BaseModel):
    # Gán giá trị cho kind.
    kind: Literal["reset"] = "reset"
    # Gán giá trị cho resetToken.
    resetToken: str


# Định nghĩa lớp VerifyOtpDeleteResult để nhóm dữ liệu và hành vi liên quan.
class VerifyOtpDeleteResult(BaseModel):
    # Gán giá trị cho kind.
    kind: Literal["delete"] = "delete"
    # Gán giá trị cho deletionToken.
    deletionToken: str


# Gán giá trị cho VerifyOtpResult.
VerifyOtpResult = Union[VerifyOtpSessionResult, VerifyOtpResetResult, VerifyOtpDeleteResult]
