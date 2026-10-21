-- ===========================================================================
-- Migration: auth.users.is_internal_admin
-- Ngày: 2026-10-21
-- Mục đích: Phân biệt "Admin nội bộ do quản trị cấp phát thủ công" với
--           "Người dùng thường đăng ký qua email".
--
-- Tác động:
--   + Thêm MỘT cột boolean vào auth.users, mặc định false.
--   + KHÔNG xóa / đổi / mất dữ liệu hiện có.
--   + Idempotent: chạy lại nhiều lần vẫn an toàn (IF NOT EXISTS).
--   + Mọi user hiện có (kể cả 2 Admin đang inactive) mặc định = false;
--     chỉ script scripts/provision_admin.py mới đặt true cho Admin nội bộ.
--
-- Cách chạy (PowerShell, từ backend_services/service_auth):
--   $env:PGPASSWORD = "<mật khẩu lấy từ .env>"
--   psql -h 127.0.0.1 -p 5433 -U wildnote_dev -d wildnote `
--        -f migrations/2026_10_21_add_is_internal_admin.sql
-- ===========================================================================

BEGIN;

ALTER TABLE auth.users
    ADD COLUMN IF NOT EXISTS is_internal_admin boolean NOT NULL DEFAULT false;

COMMENT ON COLUMN auth.users.is_internal_admin IS
    'true = Admin noi bo duoc cap phat thu cong bang scripts/provision_admin.py. '
    'Chi script cap phat moi duoc dat true; API cong khai khong duoc thay doi.';

COMMIT;
