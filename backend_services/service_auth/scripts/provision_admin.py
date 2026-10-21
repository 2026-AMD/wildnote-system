#!/usr/bin/env python
# scripts/provision_admin.py
#
# Công cụ quản trị LOCAL để cấp phát tài khoản Admin nội bộ cho Wildnote.
#
# - Chạy TỪ THƯ MỤC backend_services/service_auth:
#       %USERPROFILE%\.venvs\wildnote-auth\Scripts\python.exe scripts\provision_admin.py
#   Hoặc kiểm tra trạng thái Admin (không thay đổi gì):
#       ... python scripts\provision_admin.py --check
#
# Quy tắc an toàn:
#   + Chỉ cho phép hai vai trò: science_moderator, community_manager.
#   + Không bao giờ cấp / sửa tài khoản super_admin.
#   + Không tự ghi đè mật khẩu đang có (phải xác nhận "yes" tường minh).
#   + Không đổi role của tài khoản khác role đã chọn.
#   + Không in mật khẩu hoặc password hash ra Terminal.
#   + Mọi thay đổi nằm trong MỘT transaction (FOR UPDATE chống đua chước).
#   + is_internal_admin chỉ được đặt true bởi script này.

import argparse
import sys
from getpass import getpass
from pathlib import Path
from uuid import UUID

# Cho phép chạy trực tiếp từ thư mục scripts/
SERVICE_ROOT = Path(__file__).resolve().parent.parent
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.exc import ProgrammingError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.db.models_user import Role, User, UserRole  # noqa: E402

ALLOWED_ROLES: dict[str, str] = {
    "1": "science_moderator",
    "2": "community_manager",
}
MIN_PASSWORD_LENGTH = 12


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_role_codes(db: Session, user_id: UUID) -> list[str]:
    return list(db.scalars(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    ).all())


def find_users_with_role(db: Session, role_code: str) -> list[User]:
    return list(db.scalars(
        select(User)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(Role.code == role_code)
    ).all())


def describe_user(user: User, role_codes: list[str]) -> str:
    """Mô tả user để hiển thị (KHÔNG bao giờ in password hash)."""
    return (
        f"UUID={user.id} | email={user.email} | "
        f"active={user.is_active} verified={user.is_verified} "
        f"internal={getattr(user, 'is_internal_admin', False)} "
        f"has_password={user.password_hash is not None} "
        f"roles={role_codes}"
    )


def check_mode() -> None:
    """Hiển thị trạng thái hai tài khoản Admin hiện có, không thay đổi gì."""
    print("=== KIỂM TRA TÀI KHOẢN ADMIN HIỆN CÓ (chỉ đọc) ===")
    try:
        with SessionLocal() as db:
            for role_code in ("science_moderator", "community_manager"):
                users = find_users_with_role(db, role_code)
                print(f"\n[{role_code}] {len(users)} tài khoản:")
                if not users:
                    print("   (chưa có)")
                for user in users:
                    print("  ", describe_user(user, get_role_codes(db, user.id)))
    except ProgrammingError:
        print(
            "LỖI: Cột is_internal_admin chưa tồn tại.\n"
            "Hãy chạy migration trước: "
            "migrations/2026_10_21_add_is_internal_admin.sql"
        )
        sys.exit(1)
    print("\nKhông có thay đổi nào được thực hiện.")


def ask_role() -> str:
    print("\nChọn vai trò Admin (chỉ được chọn một):")
    print("  1) science_moderator  - Admin khoa học")
    print("  2) community_manager  - Admin cộng đồng")
    choice = input("Nhập 1 hoặc 2: ").strip()
    role_code = ALLOWED_ROLES.get(choice)
    if role_code is None:
        print("LỖI: Chỉ được cấp science_moderator hoặc community_manager.")
        sys.exit(1)
    return role_code


def ask_password() -> str | None:
    """Nhập mật khẩu hai lần, trả về None nếu người dùng bỏ trống."""
    password = getpass("Mật khẩu mới (Enter để bỏ qua phần mật khẩu): ")
    if password == "":
        return None
    confirm = getpass("Nhập lại mật khẩu: ")
    if password != confirm:
        print("LỖI: Mật khẩu nhập lại không khớp.")
        sys.exit(1)
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"LỖI: Mật khẩu phải có ít nhất {MIN_PASSWORD_LENGTH} ký tự.")
        sys.exit(1)
    return password


def ask_yes_no(question: str, default: str = "no") -> bool:
    suffix = "[y/N]" if default == "no" else "[Y/n]"
    answer = input(f"{question} {suffix} ").strip().lower()
    if answer == "":
        return default == "yes"
    return answer in ("y", "yes")


def resolve_target(db: Session, email: str, role_code: str) -> User | None:
    """Quyết định user nào sẽ được cập nhật / tạo mới.

    Trả về User nếu xác định được, None nếu cần tạo mới.
    Thoát chương trình nếu phát hiện xung đột role.
    """
    existing = find_user_by_email(db, email)

    if existing is not None:
        role_codes = get_role_codes(db, existing.id)
        if "super_admin" in role_codes:
            print("LỖI: Không bao giờ được sửa tài khoản super_admin.")
            sys.exit(1)
        if role_code not in role_codes:
            print(
                "LỖI: Tài khoản này đã có role khác "
                f"{role_codes} - không đổi role của tài khoản khác."
            )
            sys.exit(1)
        print(f"\nTìm thấy tài khoản theo email:\n  {describe_user(existing, role_codes)}")
        return existing

    # Email chưa tồn tại: tìm tài khoản hiện có đúng role để tận dụng
    candidates = find_users_with_role(db, role_code)
    if len(candidates) > 1:
        print("LỖI: Có nhiều tài khoản đã mang role này, không tự quyết được:")
        for user in candidates:
            print("  ", describe_user(user, get_role_codes(db, user.id)))
        print("Hãy xử lý trùng lặp thủ công trước.")
        sys.exit(1)

    if len(candidates) == 1:
        user = candidates[0]
        role_codes = get_role_codes(db, user.id)
        print(f"\nEmail '{email}' chưa tồn tại, nhưng đã có tài khoản role "
              f"{role_code}:\n  {describe_user(user, role_codes)}")
        if "super_admin" in role_codes:
            print("LỖI: Không bao giờ được sửa tài khoản super_admin.")
            sys.exit(1)
        if ask_yes_no(
            f"Cập nhật email của tài khoản này thành {email} "
            "và tiếp tục?"
        ):
            return user
        print("Đã hủy.")
        sys.exit(1)

    print(f"\nChưa có tài khoản nào role {role_code}. Sẽ TẠO MỚI "
          f"'{email}'.")
    if not ask_yes_no("Tiếp tục tạo mới?"):
        print("Đã hủy.")
        sys.exit(1)
    return None


def provision() -> None:
    print("=== WILDNOTE - CẤP PHÁT TÀI KHOẢN ADMIN NỘI BỘ ===")

    email = input("Email/tên đăng nhập Admin mới: ").strip().lower()
    if not email or "@" not in email or email.endswith("@example.com"):
        print("LỖI: Email không hợp lệ.")
        sys.exit(1)

    role_code = ask_role()

    try:
        with SessionLocal() as lookup_db:
            target = resolve_target(lookup_db, email, role_code)
            target_roles = (
                get_role_codes(lookup_db, target.id) if target else []
            )
    except ProgrammingError:
        print(
            "LỖI: Cột is_internal_admin chưa tồn tại.\n"
            "Hãy chạy migration trước: "
            "migrations/2026_10_21_add_is_internal_admin.sql"
        )
        sys.exit(1)

    # Nhập mật khẩu
    if target is not None and target.password_hash is not None:
        print("\nTài khoản ĐÃ có mật khẩu. "
              "Không tự động ghi đè.")
        if ask_yes_no("Bạn có chắc muốn GHI ĐÈ mật khẩu hiện tại?"):
            password = ask_password()
            if password is None:
                print("LỖI: Đã chọn ghi đè nên phải nhập mật khẩu.")
                sys.exit(1)
            set_password = True
        else:
            print("Giữ nguyên mật khẩu hiện có.")
            set_password = False
    else:
        password = ask_password()
        set_password = password is not None
        if not set_password:
            print("LỖI: Tài khoản mới phải có mật khẩu.")
            sys.exit(1)

    # Xác nhận các bước còn lại
    update_email = target is not None and target.email != email
    if target is not None:
        print(f"\nCác thay đổi sắp thực hiện trên {target.id}:")
        if update_email:
            print(f"  + Đổi email: {target.email} -> {email}")
        print("  + Đánh dấu is_internal_admin = true")
        print("  + Kích hoạt is_active = true")
        if set_password:
            print("  + Cập nhật mật khẩu (Argon2id hash)")
        if role_code not in target_roles:
            print(f"  + Gán role {role_code}")
        if not ask_yes_no("Xác nhận thực hiện?"):
            print("Đã hủy. Không có thay đổi nào.")
            sys.exit(1)
    else:
        print(f"\nSẽ tạo mới: email={email}, role={role_code}, "
              "is_internal_admin=true, is_active=true, có mật khẩu.")
        if not ask_yes_no("Xác nhận thực hiện?"):
            print("Đã hủy. Không có thay đổi nào.")
            sys.exit(1)

    # Thực hiện trong MỘT transaction
    try:
        with SessionLocal.begin() as db:
            if target is not None:
                user = db.scalar(
                    select(User)
                    .where(User.id == target.id)
                    .with_for_update(of=User)
                )
                if user is None:
                    print("LỖI: Tài khoản biến mất giữa chừng. Đã hủy.")
                    sys.exit(1)

                if update_email:
                    clash = db.scalar(
                        select(User)
                        .where(User.email == email, User.id != user.id)
                    )
                    if clash is not None:
                        print(f"LỖI: Email {email} đã được user khác dùng.")
                        sys.exit(1)
                    user.email = email

                if set_password:
                    user.password_hash = hash_password(password)  # type: ignore[union-attr]

                user.is_internal_admin = True
                user.is_active = True

                role = db.scalar(select(Role).where(Role.code == role_code))
                if role is None:
                    print(f"LỖI: Role {role_code} không tồn tại trong DB.")
                    sys.exit(1)

                link = db.scalar(
                    select(UserRole).where(
                        UserRole.user_id == user.id,
                        UserRole.role_id == role.id,
                    )
                )
                if link is None:
                    db.add(UserRole(user_id=user.id, role_id=role.id))

                # Lưu giá trị hiển thị TRƯỚC khi session đóng/commit
                # (chống DetachedInstanceError khi in "THÀNH CÔNG")
                final_email = user.email
                final_id = user.id
            else:
                clash = db.scalar(select(User).where(User.email == email))
                if clash is not None:
                    print(f"LỖI: Email {email} vừa được user khác dùng.")
                    sys.exit(1)

                role = db.scalar(select(Role).where(Role.code == role_code))
                if role is None:
                    print(f"LỖI: Role {role_code} không tồn tại trong DB.")
                    sys.exit(1)

                final_user = User(
                    email=email,
                    password_hash=hash_password(password),  # type: ignore[union-attr]
                    display_name=role_code.replace("_", " ").title(),
                    is_active=True,
                    is_verified=False,  # Admin nội bộ không cần xác minh email
                    is_internal_admin=True,
                )
                db.add(final_user)
                db.flush()  # có UUID để gán role
                db.add(UserRole(user_id=final_user.id, role_id=role.id))

                # Lưu giá trị hiển thị TRƯỚC khi session đóng/commit
                final_email = final_user.email
                final_id = final_user.id

    except ProgrammingError:
        print(
            "LỖI: Cột is_internal_admin chưa tồn tại.\n"
            "Hãy chạy migration trước: "
            "migrations/2026_10_21_add_is_internal_admin.sql"
        )
        sys.exit(1)

    print("\nTHÀNH CÔNG.")
    # Dùng giá trị đã lưu trong transaction; KHÔNG đọc final_user
    # (object đã expired/đóng session -> DetachedInstanceError)
    print(f"  Email đăng nhập : {final_email}")
    print(f"  UUID            : {final_id}")
    print(f"  Role            : {role_code}")
    print("  is_internal_admin = true | is_active = true")
    print("  (Mật khẩu đã được hash Argon2id, không hiển thị ở đây)")
    print("\nKiểm tra đăng nhập bằng POST /auth/login trên Swagger "
          "http://127.0.0.1:8000/docs")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cấp phát tài khoản Admin nội bộ Wildnote (local)."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Chỉ hiển thị trạng thái Admin hiện có, không thay đổi gì.",
    )
    args = parser.parse_args()

    if args.check:
        check_mode()
    else:
        provision()


if __name__ == "__main__":
    main()
