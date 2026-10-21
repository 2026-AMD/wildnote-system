
from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.db.models_user import User, Role, UserRole
from app.core.security import hash_password


ALLOWED_ROLES = {
    "science_moderator",
    "community_manager",
}


def main():
    print("=== WILDNOTE ADMIN PASSWORD SETUP ===")

    email = input("Admin email: ").strip().lower()
    role_code = input("Admin role: ").strip()

    if role_code not in ALLOWED_ROLES:
        print("Invalid admin role.")
        return

    if not email or email.endswith("@example.com"):
        print("Please use a valid admin email.")
        return

    # Kiểm tra tài khoản và vai trò trong PostgreSQL
    with SessionLocal() as db:
        user = db.scalar(
            select(User)
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(
                User.email == email,
                Role.code == role_code,
            )
        )

        if user is None:
            print("Admin account or role not found.")
            return

        if user.password_hash is not None:
            print("Password already configured.")
            return

    # Nhập mật khẩu mà không hiển thị trên Terminal
    password = getpass("New password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    # Hash và lưu mật khẩu trong một transaction
    with SessionLocal.begin() as db:
        user = db.scalar(
            select(User)
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(
                User.email == email,
                Role.code == role_code,
            )
            .with_for_update(of=User)
        )

        if user is None or user.password_hash is not None:
            print("Account changed. Password not updated.")
            return

        user.password_hash = hash_password(password)

    print("Admin password configured successfully.")
    print("Account activation and email verification unchanged.")


if __name__ == "__main__":
    main()
