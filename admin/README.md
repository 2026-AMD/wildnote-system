# Wildnote Admin Console

Web admin cho Wildnote — Vite + React 19 + TypeScript + Tailwind CSS v4 + Recharts.
Bám sát bản thiết kế UI trong `Project Documents/section1.png`.

## Chạy

Khởi động PostgreSQL, sau đó từ thư mục gốc repository chạy backend services:

```powershell
.\backend_services\run-local.ps1
```

Mở terminal khác và chạy admin:

```bash
cd admin
npm ci
npm run dev
```

Sau đó mở trình duyệt tại `http://localhost:5173`.

> Lưu ý: PowerShell/cmd không nhận `#` là comment — đừng dán kèm phần
> chú thích phía sau lệnh (vite sẽ báo `Unused args`).

## Kết nối backend

Copy `.env.example` → `.env` và chỉnh:

| Biến | Ý nghĩa |
|---|---|
| `VITE_API_URL` | Base URL của API gateway (mặc định `http://localhost:8000`) |

Admin luôn gọi API thật qua gateway; không còn chế độ mock hay tài khoản demo.
Các màn hình Users, Dashboard, Roles, Challenges, Events/Gamification,
Content Moderation, Species Catalogue, AI Feedback và AI/API health đọc dữ liệu
từ backend. Những thao tác chỉ được hỗ trợ bởi API mới được bật; trang không
tạo dữ liệu mẫu để thay cho dữ liệu chưa có trong database.

Species Catalogue hỗ trợ thêm/sửa/xóa bản ghi, quản lý trạng thái bảo tồn và
tải/xóa ảnh tham chiếu. Dữ liệu và ảnh được lưu ở biodiversity database/storage
để client Explore đọc qua API species dùng chung.

Bài đăng cộng đồng mới được lưu với trạng thái `pending`. Moderator có quyền
duyệt bài trong Content Moderation; bài public được approve sẽ xuất hiện trong
feed dùng chung của client. Ảnh bài đăng được lưu cùng community post media.

Tạo tài khoản quản trị cần role được hỗ trợ và mật khẩu tối thiểu 8 ký tự.
Tài khoản phải xác minh email trước khi đăng nhập.

## Phân quyền RBAC

Trang Roles đọc toàn bộ permission catalogue từ backend và cập nhật phân quyền
trên role trong database. Quyền route được nạp khi đăng nhập/khôi phục session;
community, biodiversity, AI feedback và account APIs cũng kiểm tra permission
được gán. Quyền gán cho role sẽ áp dụng cho mọi tài khoản thuộc role đó.

Permission mặc định được khai báo trong
`infrastructure/postgres/sql/03_seed_rbac_v1_2.sql`. Sau khi thay đổi seed,
chạy script một lần trên PostgreSQL local; script có thể chạy lặp lại an toàn.
Thay đổi từ trang Roles có hiệu lực với admin liên quan sau khi đăng nhập lại
hoặc khôi phục session.

| Màn hình | Route | Perm | Super Admin | Community Manager | Science Moderator |
|---|---|---|---|---|---|
| Dashboard | `/` | Any assigned admin feature | ✅ | Có thể gán | Có thể gán |
| User Management | `/users` | `auth.users.view` | ✅ | Có thể gán | Có thể gán |
| Quản lý/suspend tài khoản | — | `auth.users.manage` | ✅ | Có thể gán | Có thể gán |
| Xóa tài khoản | `/users` | Super Admin only | ✅ | ❌ | ❌ |
| Challenges | `/challenges` | `community.challenges.manage` | ✅ | Có thể gán | Có thể gán |
| Roles & Permissions | `/roles` | Super Admin only | ✅ | ❌ | ❌ |
| Gamification / Events | `/gamification` | `community.events.manage` | ✅ | Có thể gán | Có thể gán |
| Community posts | `/moderation` | `community.posts.moderate` | ✅ | Mặc định ✅ | Có thể gán |
| Community comments | `/moderation` | `community.comments.moderate` | ✅ | Mặc định ✅ | Có thể gán |
| Observations | `/moderation` | `biodiversity.observations.review` | ✅ | Có thể gán | Mặc định ✅ |
| Content reports | `/reports` | `community.posts.moderate` hoặc `community.comments.moderate` | ✅ | Mặc định ✅ | Có thể gán |
| Species catalogue | `/species` | `biodiversity.species.*`, `biodiversity.media.manage` | ✅ | Có thể gán | Mặc định ✅ |
| AI Feedback | `/ai-feedback` | `ai.feedback.review` | ✅ | Có thể gán | Mặc định ✅ |
| AI health / quota | `/ai-api` | `ai.quota.view` | ✅ | Có thể gán | Mặc định ✅ |

Các mặc định role có thể thay đổi trực tiếp trên màn hình Roles. Tạo tài khoản
moderator/manager chỉ gán role; Super Admin cấu hình các feature dùng được
trong Roles & Permissions. Tạo tài khoản admin và xóa tài khoản vẫn là quyền
Super Admin.

## Scripts

- `npm run dev` — dev server
- `npm run build` — build production vào `dist/`
- `npx tsc -b` — kiểm tra kiểu
