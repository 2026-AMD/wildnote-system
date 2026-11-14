# Microservice Module: errors.py
"""Uniform error contract for the auth service.

Every error response body is ``{"code": "...", "message": "..."}`` so the
mobile client can map codes to localized messages (see frontend
``types/auth.ts`` -> AUTH_ERROR_MESSAGES).
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: logging.
import logging

# Nạp thành phần cần dùng: FastAPI, Request.
from fastapi import FastAPI, Request
# Nạp thành phần cần dùng: RequestValidationError.
from fastapi.exceptions import RequestValidationError
# Nạp thành phần cần dùng: JSONResponse.
from fastapi.responses import JSONResponse
# Nạp thành phần cần dùng: HTTPException.
from starlette.exceptions import HTTPException as StarletteHTTPException

# Gán giá trị cho logger.
logger = logging.getLogger("wildnote.auth.errors")


# Định nghĩa lớp ApiError để nhóm dữ liệu và hành vi liên quan.
class ApiError(Exception):
    """Application error carrying a stable machine-readable code."""

    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self, code: str, message: str, status_code: int = 400):
        # Gọi super().__init__ để thực hiện bước xử lý.
        super().__init__(message)
        # Gán giá trị cho self.code.
        self.code = code
        # Gán giá trị cho self.message.
        self.message = message
        # Gán giá trị cho self.status_code.
        self.status_code = status_code


# Codes used by the mobile client (kept in sync with frontend types/auth.ts)
ERROR_INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
# Gán giá trị cho ERROR_EMAIL_TAKEN.
ERROR_EMAIL_TAKEN = "EMAIL_TAKEN"
# Gán giá trị cho ERROR_EMAIL_NOT_VERIFIED.
ERROR_EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
# Gán giá trị cho ERROR_ACCOUNT_DISABLED.
ERROR_ACCOUNT_DISABLED = "ACCOUNT_DISABLED"
# Gán giá trị cho ERROR_OTP_INVALID.
ERROR_OTP_INVALID = "OTP_INVALID"
# Gán giá trị cho ERROR_OTP_EXPIRED.
ERROR_OTP_EXPIRED = "OTP_EXPIRED"
# Gán giá trị cho ERROR_TOO_MANY_ATTEMPTS.
ERROR_TOO_MANY_ATTEMPTS = "TOO_MANY_ATTEMPTS"
# Gán giá trị cho ERROR_RESEND_TOO_FAST.
ERROR_RESEND_TOO_FAST = "RESEND_TOO_FAST"
# Gán giá trị cho ERROR_RESET_TOKEN_INVALID.
ERROR_RESET_TOKEN_INVALID = "RESET_TOKEN_INVALID"
# Gán giá trị cho ERROR_REFRESH_INVALID.
ERROR_REFRESH_INVALID = "REFRESH_INVALID"
# Gán giá trị cho ERROR_UNAUTHORIZED.
ERROR_UNAUTHORIZED = "UNAUTHORIZED"
# Gán giá trị cho ERROR_FORBIDDEN.
ERROR_FORBIDDEN = "FORBIDDEN"
# Gán giá trị cho ERROR_SIGN_OUT_RESTRICTED.
ERROR_SIGN_OUT_RESTRICTED = "SIGN_OUT_RESTRICTED"
# Gán giá trị cho ERROR_VALIDATION.
ERROR_VALIDATION = "VALIDATION_ERROR"
# Gán giá trị cho ERROR_PASSWORD_TOO_WEAK.
ERROR_PASSWORD_TOO_WEAK = "PASSWORD_TOO_WEAK"
# Gán giá trị cho ERROR_UNKNOWN.
ERROR_UNKNOWN = "UNKNOWN"


# Định nghĩa hàm _http_code và các bước xử lý của hàm.
def _http_code(status_code: int) -> str:
    # Trả kết quả cho nơi gọi hàm.
    return {
        401: ERROR_UNAUTHORIZED,
        403: ERROR_FORBIDDEN,
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }.get(status_code, f"HTTP_{status_code}")


# Định nghĩa hàm install_error_handlers và các bước xử lý của hàm.
def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error_handler(request: Request, exc: ApiError):
        # Trả kết quả cho nơi gọi hàm.
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError):
        # Gán giá trị cho parts.
        parts: list[str] = []
        # Duyệt lần lượt các phần tử qua error.
        for error in exc.errors():
            # Gán giá trị cho location.
            location = ".".join(
                str(item) for item in error.get("loc", ()) if item != "body"
            )
            # Gán giá trị cho message.
            message = error.get("msg", "Invalid value")
            # Gọi parts.append để thực hiện bước xử lý.
            parts.append(f"{location}: {message}" if location else message)
        # Trả kết quả cho nơi gọi hàm.
        return JSONResponse(
            status_code=422,
            content={
                "code": ERROR_VALIDATION,
                "message": "; ".join(parts) or "Invalid request body.",
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request: Request, exc: StarletteHTTPException):
        # Trả kết quả cho nơi gọi hàm.
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": _http_code(exc.status_code),
                "message": str(exc.detail),
            },
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception):
        # Gọi logger.exception để thực hiện bước xử lý.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        # Trả kết quả cho nơi gọi hàm.
        return JSONResponse(
            status_code=500,
            content={
                "code": ERROR_UNKNOWN,
                "message": "Something went wrong. Please try again.",
            },
        )
