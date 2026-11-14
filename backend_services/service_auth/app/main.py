# Microservice Module: main.py
import asyncio
# Nạp thành phần cần dùng: logging.
import logging
# Nạp thành phần cần dùng: asynccontextmanager, suppress.
from contextlib import asynccontextmanager, suppress
# Nạp thành phần cần dùng: datetime, timedelta, timezone.
from datetime import datetime, timedelta, timezone

# Nạp thành phần cần dùng: FastAPI.
from fastapi import FastAPI
# Nạp thành phần cần dùng: CORSMiddleware.
from fastapi.middleware.cors import CORSMiddleware
# Nạp thành phần cần dùng: delete, or_.
from sqlalchemy import delete, or_

# Import config FIRST so .env is loaded before the engine is created.
from app import config  # noqa: F401
# Nạp thành phần cần dùng: install_error_handlers.
from app.core.errors import install_error_handlers
# Nạp thành phần cần dùng: Base, SessionLocal, engine.
from app.db.database import Base, SessionLocal, engine
# Nạp thành phần cần dùng: models_user.
from app.db import models_user  # Register SQLAlchemy models
# Nạp thành phần cần dùng: configure_schema, ensure_auth_id_types.
from app.db_setup import configure_schema, ensure_auth_id_types
# Nạp thành phần cần dùng: models_auth.
from app import models_auth  # Register token/OTP models
# Nạp thành phần cần dùng: OAuthLogin, OtpCode, PasswordResetToken.
from app.models_auth import OAuthLogin, OtpCode, PasswordResetToken, RefreshToken
# Nạp thành phần cần dùng: router.
from app.routes.oauth import router as oauth_router
# Nạp thành phần cần dùng: admin_router, bootstrap_admin, system_admin_router.
from app.routes.auth import (
    admin_router,
    bootstrap_admin,
    system_admin_router,
    ensure_default_roles,
    router as auth_router,
)

# Gọi configure_schema để thực hiện bước xử lý.
configure_schema()  # search_path=auth for PostgreSQL, before any connection
# Gán giá trị cho logger.
logger = logging.getLogger("wildnote.auth.cleanup")
# Gán giá trị cho CLEANUP_INTERVAL_SECONDS.
CLEANUP_INTERVAL_SECONDS = 60 * 60


# Định nghĩa hàm cleanup_expired_auth_records và các bước xử lý của hàm.
def cleanup_expired_auth_records() -> None:
    """Delete expired auth artifacts while retaining recent replay evidence."""
    # Gán giá trị cho cutoff.
    cutoff = datetime.now(timezone.utc) - timedelta(days=1)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(delete(OAuthLogin).where(OAuthLogin.expires_at < datetime.now(timezone.utc)))
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(delete(RefreshToken).where(RefreshToken.expires_at < cutoff))
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            delete(PasswordResetToken).where(
                or_(
                    PasswordResetToken.expires_at < cutoff,
                    PasswordResetToken.used_at < cutoff,
                )
            )
        )
        # Gọi db.execute để thực hiện bước xử lý.
        db.execute(
            delete(OtpCode).where(
                or_(OtpCode.expires_at < cutoff, OtpCode.consumed_at < cutoff)
            )
        )
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()


# Định nghĩa hàm _token_cleanup_loop và các bước xử lý của hàm.
async def _token_cleanup_loop() -> None:
    # Lặp lại xử lý khi điều kiện vẫn đúng.
    while True:
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Đánh giá biểu thức tại bước này.
            await asyncio.to_thread(cleanup_expired_auth_records)
        except Exception:
            # Gọi logger.exception để thực hiện bước xử lý.
            logger.exception("Expired auth-record cleanup failed")
        # Đánh giá biểu thức tại bước này.
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # PostgreSQL schema is owned by the SQL baseline in
    # infrastructure/postgres/sql (scripts 00-05) — never create tables here.
    # SQLite (legacy local dev only) still bootstraps its tables automatically.
    if config.DATABASE_URL.startswith("sqlite"):
        # Gọi Base.metadata.create_all để thực hiện bước xử lý.
        Base.metadata.create_all(bind=engine)
    else:
        # Idempotent self-heal: align auth id columns with the legacy
        # String(36) models (infrastructure SQL is not ours to edit).
        ensure_auth_id_types()

    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with SessionLocal() as db:
        # Gọi ensure_default_roles để thực hiện bước xử lý.
        ensure_default_roles(db)
        # Gọi db.commit để thực hiện bước xử lý.
        db.commit()
        # Gọi bootstrap_admin để thực hiện bước xử lý.
        bootstrap_admin(db)

    # Gán giá trị cho cleanup_task.
    cleanup_task = asyncio.create_task(_token_cleanup_loop())
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Đánh giá biểu thức tại bước này.
        yield
    finally:
        # Gọi cleanup_task.cancel để thực hiện bước xử lý.
        cleanup_task.cancel()
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with suppress(asyncio.CancelledError):
            # Đánh giá biểu thức tại bước này.
            await cleanup_task


# Gán giá trị cho app.
app = FastAPI(
    title="Wildnote Authentication Service",
    version="2.0.0",
    lifespan=lifespan,
)

# Gọi install_error_handlers để thực hiện bước xử lý.
install_error_handlers(app)

# Gọi app.add_middleware để thực hiện bước xử lý.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(auth_router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(oauth_router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(admin_router)
# Gọi app.include_router để thực hiện bước xử lý.
app.include_router(system_admin_router)


@app.get("/health", tags=["Health"])
def health_check():
    # Trả kết quả cho nơi gọi hàm.
    return {"status": "ok"}
