# Microservice Module: repo.py
# Hàm truy vấn User / Role / Permission từ PostgreSQL.
# Tách riêng để routes và dependencies dùng chung và dễ mock trong test.

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models_user import (
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)


def find_user_by_email(db: Session, email: str) -> User | None:
    """Tìm user theo email (đã chuẩn hóa chữ thường)."""
    return db.scalar(
        select(User).where(User.email == email.strip().lower())
    )


def get_user_by_id(db: Session, user_id: UUID) -> User | None:
    """Tìm user theo UUID."""
    return db.scalar(
        select(User).where(User.id == user_id)
    )


def get_user_roles(db: Session, user_id: UUID) -> list[str]:
    """Lấy danh sách role code của user từ auth.user_roles."""
    return list(db.scalars(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
        .order_by(Role.code)
    ).all())


def get_user_permissions(db: Session, user_id: UUID) -> set[str]:
    """Lấy tập permission code của user từ RBAC thật trong database.

    Đường join: users -> user_roles -> role_permissions -> permissions
    """
    return set(db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id)
    ).all())


def get_role_id_by_code(db: Session, role_code: str) -> UUID | None:
    """Lấy UUID của một role theo code."""
    return db.scalar(
        select(Role.id).where(Role.code == role_code)
    )
