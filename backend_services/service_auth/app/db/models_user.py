# Microservice Module: models_user.py
import uuid
# Nạp thành phần cần dùng: datetime, timezone.
from datetime import datetime, timezone

# Nạp thành phần cần dùng: Boolean, DateTime, ForeignKey.
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
)
# Nạp thành phần cần dùng: Mapped, mapped_column, relationship.
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Nạp thành phần cần dùng: Base.
from app.db.database import Base


# Định nghĩa hàm utc_now và các bước xử lý của hàm.
def utc_now() -> datetime:
    # Trả kết quả cho nơi gọi hàm.
    return datetime.now(timezone.utc)


# Định nghĩa lớp User để nhóm dữ liệu và hành vi liên quan.
class User(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "users"

    # Gán giá trị cho id.
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    # Gán giá trị cho email.
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    # Gán giá trị cho password_hash.
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    # Only provisioned administrators have a username; customers keep email/SSO.
    username: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)
    # Gán giá trị cho display_name.
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    # Gán giá trị cho avatar_url.
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Gán giá trị cho phone.
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # Gán giá trị cho location.
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Incrementing this value invalidates every access JWT minted earlier.
    # Refresh tokens are still revoked separately so both token types stop.
    session_version: Mapped[int] = mapped_column(default=0, nullable=False)

    # Gán giá trị cho is_active.
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    # Gán giá trị cho is_verified.
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    # Gán giá trị cho updated_at.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    # Gán giá trị cho roles.
    roles: Mapped[list["Role"]] = relationship(
        secondary="user_roles",
        primaryjoin="User.id == UserRole.user_id",
        secondaryjoin="Role.id == UserRole.role_id",
        back_populates="users",
        lazy="selectin",
    )


# Định nghĩa lớp Role để nhóm dữ liệu và hành vi liên quan.
class Role(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "roles"

    # Gán giá trị cho id.
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    # Gán giá trị cho code.
    code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    # Gán giá trị cho name.
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Gán giá trị cho description.
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Gán giá trị cho is_system.
    is_system: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    # Gán giá trị cho created_at.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    # Gán giá trị cho users.
    users: Mapped[list["User"]] = relationship(
        secondary="user_roles",
        primaryjoin="Role.id == UserRole.role_id",
        secondaryjoin="User.id == UserRole.user_id",
        back_populates="roles",
        lazy="selectin",
    )


# Định nghĩa lớp UserRole để nhóm dữ liệu và hành vi liên quan.
class UserRole(Base):
    # Gán giá trị cho __tablename__.
    __tablename__ = "user_roles"

    # Gán giá trị cho user_id.
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # Gán giá trị cho role_id.
    role_id: Mapped[str] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # Gán giá trị cho assigned_by.
    assigned_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Gán giá trị cho assigned_at.
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
