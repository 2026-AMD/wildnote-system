# Microservice Module: errors.py
"""Uniform error contract for the auth service.

Every error response body is ``{"code": "...", "message": "..."}`` so the
mobile client can map codes to localized messages (see frontend
``types/auth.ts`` -> AUTH_ERROR_MESSAGES).
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("wildnote.auth.errors")


class ApiError(Exception):
    """Application error carrying a stable machine-readable code."""

    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


# Codes used by the mobile client (kept in sync with frontend types/auth.ts)
ERROR_INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
ERROR_EMAIL_TAKEN = "EMAIL_TAKEN"
ERROR_EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
ERROR_ACCOUNT_DISABLED = "ACCOUNT_DISABLED"
ERROR_OTP_INVALID = "OTP_INVALID"
ERROR_OTP_EXPIRED = "OTP_EXPIRED"
ERROR_TOO_MANY_ATTEMPTS = "TOO_MANY_ATTEMPTS"
ERROR_RESEND_TOO_FAST = "RESEND_TOO_FAST"
ERROR_RESET_TOKEN_INVALID = "RESET_TOKEN_INVALID"
ERROR_REFRESH_INVALID = "REFRESH_INVALID"
ERROR_UNAUTHORIZED = "UNAUTHORIZED"
ERROR_FORBIDDEN = "FORBIDDEN"
ERROR_SIGN_OUT_RESTRICTED = "SIGN_OUT_RESTRICTED"
ERROR_VALIDATION = "VALIDATION_ERROR"
ERROR_PASSWORD_TOO_WEAK = "PASSWORD_TOO_WEAK"
ERROR_UNKNOWN = "UNKNOWN"


def _http_code(status_code: int) -> str:
    return {
        401: ERROR_UNAUTHORIZED,
        403: ERROR_FORBIDDEN,
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }.get(status_code, f"HTTP_{status_code}")


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error_handler(request: Request, exc: ApiError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError):
        parts: list[str] = []
        for error in exc.errors():
            location = ".".join(
                str(item) for item in error.get("loc", ()) if item != "body"
            )
            message = error.get("msg", "Invalid value")
            parts.append(f"{location}: {message}" if location else message)
        return JSONResponse(
            status_code=422,
            content={
                "code": ERROR_VALIDATION,
                "message": "; ".join(parts) or "Invalid request body.",
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request: Request, exc: StarletteHTTPException):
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
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "code": ERROR_UNKNOWN,
                "message": "Something went wrong. Please try again.",
            },
        )
