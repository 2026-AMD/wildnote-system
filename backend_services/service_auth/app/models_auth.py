# Microservice Module: models_auth.py
"""SQLAlchemy models for auth tables that the service owns beyond users/roles.

NOTE: these models live OUTSIDE ``app/db`` on purpose — that folder stays
untouched. Tables are created by the SQL baseline in
``infrastructure/postgres/sql`` (script 05 for ``otp_codes``); SQLAlchemy
maps onto them.

In PostgreSQL the tables live in the ``auth`` schema (search_path is set on
connect by ``app/db_setup.py`` and new models are schema-qualified through
``config.DB_SCHEMA_AUTH``). Tests may clear ``DB_SCHEMA_AUTH`` to run on
plain SQLite.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app import config
from app.db.database import Base

_SCHEMA = config.DB_SCHEMA_AUTH
_AUTH_ARGS = {"schema": _SCHEMA} if _SCHEMA else {}


def utc_now() -> datetime:
    from datetime import timezone

    return datetime.now(timezone.utc)


def _user_fk() -> str:
    # The legacy User table is registered in SQLAlchemy metadata WITHOUT a
    # schema (search_path=auth resolves it physically at the DB). The FK
    # string must match the metadata name, or SQLAlchemy raises
    # NoReferencedTableError during flush.
    return "users.id"


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = dict(_AUTH_ARGS)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    # user_id is VARCHAR(36) in the live DB (service boot patches the
    # legacy UUID baseline) — map it as String, NOT Uuid, or every
    # UPDATE ... WHERE user_id = ... crashes with "varchar = uuid".
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Set when the token was retired by rotation: presenting it again means
    # theft (reuse) and the whole token family must be revoked. Tokens
    # revoked by logout/password-reset keep this NULL.
    replaced_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    __table_args__ = dict(_AUTH_ARGS)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class AccountDeletionToken(Base):
    """Short-lived, one-use proof that the account owner confirmed deletion."""

    __tablename__ = "account_deletion_tokens"
    __table_args__ = dict(_AUTH_ARGS)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class OtpCode(Base):
    __tablename__ = "otp_codes"
    __table_args__ = dict(_AUTH_ARGS)

    # Composite uniqueness: one active code per (email, purpose), resent
    # codes overwrite the previous row (matches dev-driver behaviour).
    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    purpose: Mapped[str] = mapped_column(String(20), primary_key=True)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_log"
    __table_args__ = dict(_AUTH_ARGS)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey(_user_fk(), ondelete="SET NULL"))
    target_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey(_user_fk(), ondelete="SET NULL"))
    action_code: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, "postgresql"), default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class OAuthAccount(Base):
    """Map the existing auth.oauth_accounts table; identity is provider + subject."""

    __tablename__ = "oauth_accounts"
    __table_args__ = (UniqueConstraint("provider", "provider_subject"), dict(_AUTH_ARGS))

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class OAuthLogin(Base):
    """Short-lived browser state and one-use PKCE-bound login codes, never tokens."""

    __tablename__ = "oauth_login_attempts"
    __table_args__ = dict(_AUTH_ARGS)

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    client_state: Mapped[str] = mapped_column(String(256), nullable=False)
    code_challenge: Mapped[str] = mapped_column(String(43), nullable=False)
    browser_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_verifier: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    callback_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    code_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    exchanged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE")
    )
