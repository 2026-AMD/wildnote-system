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
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime.
from datetime import datetime

# Nạp thành phần cần dùng: JSON, DateTime, ForeignKey.
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
# Nạp thành phần cần dùng: JSONB.
from sqlalchemy.dialects.postgresql import JSONB
# Nạp thành phần cần dùng: Mapped, mapped_column.
from sqlalchemy.orm import Mapped, mapped_column

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: Base.
from app.db.database import Base

# Gán giá trị cho _SCHEMA.
_SCHEMA = config.DB_SCHEMA_AUTH
# Gán giá trị cho _AUTH_ARGS.
_AUTH_ARGS = {"schema": _SCHEMA} if _SCHEMA else {}


# Định nghĩa hàm utc_now và các bước xử lý của hàm.
def utc_now() -> datetime:
    # Nạp thành phần cần dùng: timezone.
    from datetime import timezone

    # Trả kết quả cho nơi gọi hàm.
    return datetime.now(timezone.utc)


# Định nghĩa hàm _user_fk và các bước xử lý của hàm.
def _user_fk() -> str:
    # The legacy User table is registered in SQLAlchemy metadata WITHOUT a
    # schema (search_path=auth resolves it physically at the DB). The FK
    # string must match the metadata name, or SQLAlchemy raises
    # NoReferencedTableError during flush.
    return "users.id"


# Định nghĩa lớp RefreshToken để nhóm dữ liệu và hành vi liên quan.
class RefreshToken(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "refresh_tokens"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Gán giá trị cho id.
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    # user_id is VARCHAR(36) in the live DB (service boot patches the
    # legacy UUID baseline) — map it as String, NOT Uuid, or every
    # UPDATE ... WHERE user_id = ... crashes with "varchar = uuid".
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    # Gán giá trị cho token_hash.
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # Gán giá trị cho expires_at.
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Gán giá trị cho revoked_at.
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Set when the token was retired by rotation: presenting it again means
    # theft (reuse) and the whole token family must be revoked. Tokens
    # revoked by logout/password-reset keep this NULL.
    replaced_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


# Định nghĩa lớp PasswordResetToken để nhóm dữ liệu và hành vi liên quan.
class PasswordResetToken(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "password_reset_tokens"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Gán giá trị cho id.
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    # Gán giá trị cho user_id.
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    # Gán giá trị cho token_hash.
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # Gán giá trị cho expires_at.
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Gán giá trị cho used_at.
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


# Định nghĩa lớp AccountDeletionToken để nhóm dữ liệu và hành vi liên quan.
class AccountDeletionToken(Base):
    """Short-lived, one-use proof that the account owner confirmed deletion."""

    # Gán giá trị cho __tablename__.
    __tablename__ = "account_deletion_tokens"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Gán giá trị cho id.
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Gán giá trị cho user_id.
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    # Gán giá trị cho token_hash.
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # Gán giá trị cho expires_at.
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Gán giá trị cho used_at.
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


# Định nghĩa lớp OtpCode để nhóm dữ liệu và hành vi liên quan.
class OtpCode(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "otp_codes"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Composite uniqueness: one active code per (email, purpose), resent
    # codes overwrite the previous row (matches dev-driver behaviour).
    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    # Gán giá trị cho purpose.
    purpose: Mapped[str] = mapped_column(String(20), primary_key=True)
    # Gán giá trị cho code_hash.
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    # Gán giá trị cho attempts.
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Gán giá trị cho last_sent_at.
    last_sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Gán giá trị cho expires_at.
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Gán giá trị cho consumed_at.
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


# Định nghĩa lớp AdminAuditLog để nhóm dữ liệu và hành vi liên quan.
class AdminAuditLog(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "admin_audit_log"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Gán giá trị cho id.
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Gán giá trị cho actor_user_id.
    actor_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey(_user_fk(), ondelete="SET NULL"))
    # Gán giá trị cho target_user_id.
    target_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey(_user_fk(), ondelete="SET NULL"))
    # Gán giá trị cho action_code.
    action_code: Mapped[str] = mapped_column(String(80), nullable=False)
    # Gán giá trị cho payload.
    payload: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, "postgresql"), default=dict)
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


# Định nghĩa lớp OAuthAccount để nhóm dữ liệu và hành vi liên quan.
class OAuthAccount(Base):
    """Map the existing auth.oauth_accounts table; identity is provider + subject."""

    # Gán giá trị cho __tablename__.
    __tablename__ = "oauth_accounts"
    # Gán giá trị cho __table_args__.
    __table_args__ = (UniqueConstraint("provider", "provider_subject"), dict(_AUTH_ARGS))

    # Gán giá trị cho id.
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Gán giá trị cho user_id.
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE"), nullable=False, index=True
    )
    # Gán giá trị cho provider.
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    # Gán giá trị cho provider_subject.
    provider_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


# Định nghĩa lớp OAuthLogin để nhóm dữ liệu và hành vi liên quan.
class OAuthLogin(Base):
    """Short-lived browser state and one-use PKCE-bound login codes, never tokens."""

    # Gán giá trị cho __tablename__.
    __tablename__ = "oauth_login_attempts"
    # Gán giá trị cho __table_args__.
    __table_args__ = dict(_AUTH_ARGS)

    # Gán giá trị cho state_hash.
    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Gán giá trị cho provider.
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    # Gán giá trị cho redirect_uri.
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    # Gán giá trị cho client_state.
    client_state: Mapped[str] = mapped_column(String(256), nullable=False)
    # Gán giá trị cho code_challenge.
    code_challenge: Mapped[str] = mapped_column(String(43), nullable=False)
    # Gán giá trị cho browser_hash.
    browser_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Gán giá trị cho nonce.
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    # Gán giá trị cho provider_verifier.
    provider_verifier: Mapped[str] = mapped_column(String(128), nullable=False)
    # Gán giá trị cho expires_at.
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # Gán giá trị cho callback_used_at.
    callback_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Gán giá trị cho code_hash.
    code_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Gán giá trị cho exchanged_at.
    exchanged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Gán giá trị cho user_id.
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey(_user_fk(), ondelete="CASCADE")
    )
