# Microservice Module: main.py
import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, or_

# Import config FIRST so .env is loaded before the engine is created.
from app import config  # noqa: F401
from app.core.errors import install_error_handlers
from app.db.database import Base, SessionLocal, engine
from app.db import models_user  # Register SQLAlchemy models
from app.db_setup import configure_schema, ensure_auth_id_types
from app import models_auth  # Register token/OTP models
from app.models_auth import OAuthLogin, OtpCode, PasswordResetToken, RefreshToken
from app.routes.oauth import router as oauth_router
from app.routes.auth import (
    admin_router,
    bootstrap_admin,
    system_admin_router,
    ensure_default_roles,
    router as auth_router,
)

configure_schema()  # search_path=auth for PostgreSQL, before any connection
logger = logging.getLogger("wildnote.auth.cleanup")
CLEANUP_INTERVAL_SECONDS = 60 * 60


def cleanup_expired_auth_records() -> None:
    """Delete expired auth artifacts while retaining recent replay evidence."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=1)
    with SessionLocal() as db:
        db.execute(delete(OAuthLogin).where(OAuthLogin.expires_at < datetime.now(timezone.utc)))
        db.execute(delete(RefreshToken).where(RefreshToken.expires_at < cutoff))
        db.execute(
            delete(PasswordResetToken).where(
                or_(
                    PasswordResetToken.expires_at < cutoff,
                    PasswordResetToken.used_at < cutoff,
                )
            )
        )
        db.execute(
            delete(OtpCode).where(
                or_(OtpCode.expires_at < cutoff, OtpCode.consumed_at < cutoff)
            )
        )
        db.commit()


async def _token_cleanup_loop() -> None:
    while True:
        try:
            await asyncio.to_thread(cleanup_expired_auth_records)
        except Exception:
            logger.exception("Expired auth-record cleanup failed")
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # PostgreSQL schema is owned by the SQL baseline in
    # infrastructure/postgres/sql (scripts 00-05) — never create tables here.
    # SQLite (legacy local dev only) still bootstraps its tables automatically.
    if config.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    else:
        # Idempotent self-heal: align auth id columns with the legacy
        # String(36) models (infrastructure SQL is not ours to edit).
        ensure_auth_id_types()

    with SessionLocal() as db:
        ensure_default_roles(db)
        db.commit()
        bootstrap_admin(db)

    cleanup_task = asyncio.create_task(_token_cleanup_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task


app = FastAPI(
    title="Wildnote Authentication Service",
    version="2.0.0",
    lifespan=lifespan,
)

install_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(oauth_router)
app.include_router(admin_router)
app.include_router(system_admin_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
