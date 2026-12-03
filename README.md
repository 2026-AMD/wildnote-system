# 🌿 WildNote — Hệ Thống Giám Sát Đa Dạng Sinh Học Đô Thị Thông Minh (AI-Assisted Biodiversity Monitoring Platform)

> **Dành cho Đội ngũ Phát triển (Dev Team), Kỹ sư Vận hành (DevOps) & Nghiên cứu Khoa học**  
> Dự án tích hợp **Kiến trúc Microservices**, **Mạng nơ-ron Thị giác AI Đa tầng (Online ViT-B/16 + VLM & Offline On-Device)**, **Cơ sở dữ liệu Không gian Địa lý PostGIS**, **Hệ thống Gamification & Mạng xã hội Bảo tồn**, và **Trợ lý Sinh thái học AI Chatbot**.

---

## 📑 Mục lục Tài liệu

1. [Tổng quan Dự án & Nền tảng Ứng dụng](#1-tổng-quan-dự-án--nền-tảng-ứng-dụng)
2. [Kiến trúc Tổng thể Hệ thống (End-to-End Architecture)](#2-kiến-trúc-tổng-thể-hệ-thống-end-to-end-architecture)
3. [Phân tích Chi tiết Từng Dịch vụ & Luồng Gọi Chéo (Microservices & Inter-Service Flow)](#3-phân-tích-chi-tiết-từng-dịch-vụ--luồng-gọi-chéo-microservices--inter-service-flow)
4. [Danh mục API Gateway, Bảng Tra Cứu Endpoint & Bộ Postman (`postman/`)](#4-danh-mục-api-gateway--bảng-tra-cứu-endpoint)
5. [Kiến trúc Cơ sở Dữ liệu Đa Schema, PostGIS & Hướng Dẫn Trích Xuất pgAdmin](#5-kiến-trúc-cơ-sở-dữ-liệu-đa-schema--postgis)
6. [Hệ thống Trí tuệ Nhân tạo (AI Engine): Online, Offline & Chatbot](#6-hệ-thống-trí-tuệ-nhân-tạo-ai-engine-online-offline--chatbot)
7. [Kịch bản Nghiệp vụ & Ví dụ Thực tế Cho Đội Dev (Developer Walkthroughs)](#7-kịch-bản-nghiệp-vụ--ví-dụ-thực-tế-cho-đội-dev-developer-walkthroughs)
8. [Kiến trúc Bảo mật & Phân quyền RBAC (Security & Access Control)](#8-kiến-trúc-bảo-mật--phân-quyền-rbac-security--access-control)
9. [Độ Chịu Tải, Năng Lực Xử Lý & Đo Đạc Hiệu Năng (Load Capacity & Benchmarks)](#9-độ-chịu-tải-năng-lực-xử-lý--đo-đạc-hiệu-năng-load-capacity--benchmarks)
10. [Hướng dẫn Triển khai Production (Production Deployment Guide)](#10-hướng-dẫn-triển-khai-production-production-deployment-guide)
11. [Đăng nhập Google và Facebook](#11-đăng-nhập-google-và-facebook)
12. [Hướng dẫn Chạy Cloudflare Tunnel (4G/Internet) & Các File Cần Thay Đổi](#12-hướng-dẫn-chạy-cloudflare-tunnel-4ginternet--các-file-cần-thay-đổi)
13. [Lệnh Terminal Khởi Chạy Nhanh Cho Developer (Quickstart Commands)](#13-lệnh-terminal-khởi-chạy-nhanh-cho-developer-quickstart-commands)

---

## 1. Tổng quan Dự án & Nền tảng Ứng dụng

**WildNote** là nền tảng Citizen Science (Khoa học công dân) toàn diện phục vụ thu thập dữ liệu, phân loại sinh vật học và bảo tồn hệ sinh thái đô thị tại Việt Nam. Dự án giải quyết thách thức nhận diện chính xác 249 loài sinh vật (cây thân gỗ, hoa cảnh, thảo mộc, động vật đô thị) ngay cả trong điều kiện mạng chập chờn hoặc ngoại tuyến hoàn toàn ngoài thực địa.

Hệ thống được phát triển với 3 giao diện người dùng tương tác với 1 cụm Microservices backend:

1. **Desktop Web Admin (`admin/`)**:
   - Xây dựng bằng: **React 19 + TypeScript + Vite + Tailwind CSS v4 + Zustand + Recharts + Lucide Icons**.
   - Cổng mặc định: `5173`.
   - Phục vụ 3 nhóm quản trị viên: _Super Admin_ (quản lý người dùng, phân quyền RBAC, audit log), _Science Moderator_ (biên tập danh mục loài, tải ảnh mẫu tham chiếu, duyệt đề xuất loài mới), và _Community Manager_ (kiểm duyệt nội dung bài viết, bình luận, quản lý sự kiện, thử thách, xử lý ticket hỗ trợ).
2. **Customer Web Client (`frontend_app/` - Expo Web)**:
   - Xây dựng bằng: **React Native Web + Expo 58 + Zustand + Axios**.
   - Cổng mặc định: `8081` (truy cập qua trình duyệt máy tính/tablet).
   - Phục vụ người dùng tra cứu danh mục loài, xem bản đồ đa dạng sinh học trực quan, bảng xếp hạng và tải ảnh nhận diện AI từ trình duyệt.
3. **Mobile App Client (`frontend_app/` - Expo Go / Native)**:
   - Xây dựng bằng: **React Native + Expo SDK 58 + React Navigation (Native Stack & Bottom Tabs) + Expo Camera + Expo Location + Expo Haptics + Reanimated**.
   - Phục vụ người dùng chụp ảnh sinh vật thực địa qua khung ngắm (Viewfinder), trích xuất tọa độ GPS, quét AI Online/Offline và lưu vào Sổ tay sinh thái cá nhân.

---

## 2. Kiến trúc Tổng thể Hệ thống (End-to-End Architecture)

Hệ thống áp dụng kiến trúc **Microservices độc lập** được che chắn phía sau một **Reverse Proxy API Gateway** duy nhất. Dưới đây là sơ đồ tương tác tổng thể:

```mermaid
flowchart TB
    subgraph Clients["TẦNG GIAO DIỆN CLIENTS"]
        AdminWeb["🖥️ Desktop Web Admin\n(React 19 + Vite)\nPort :5173"]
        MobileApp["📱 Mobile App Client\n(React Native / Expo Go)\nPort :8081"]
        WebClient["🌐 Customer Web Client\n(Expo Web)\nPort :8081"]
    end

    subgraph GatewayLayer["TẦNG ĐIỀU PHỐI (API GATEWAY)"]
        Gateway["⚡ FastAPI Reverse Proxy Gateway\n(0.0.0.0:8000)\n• CORS Config • Route Dispatching\n• Hop-by-hop Stripping • Health Aggregation"]
    end

    subgraph Microservices["TẦNG MICROSERVICES NỘI BỘ (Chỉ lắng nghe 127.0.0.1)"]
        AuthSvc["🔐 1. Auth & RBAC Service\nPort :8010\n• Đăng ký, Đăng nhập, JWT HS256\n• Refresh Token Rotation\n• OTP Email SMTP • User Profile"]
        VisionSvc["👁️ 2. AI Vision Service\nPort :8012\n• Viewfinder Cropping & Normalization\n• ViT-B/16 (768-dim) Feature Extract\n• Whitened Ridge + Class Prototypes\n• Hybrid VLM Verification (gpt-4o-mini)"]
        BioSvc["🌿 3. Biodiversity Service\nPort :8013\n• Danh mục 249 loài (Species Catalog)\n• Upload ảnh mẫu tham chiếu loài\n• PostGIS Spatial Map (BBox / Radial)\n• Duyệt đề xuất loài (Proposals)"]
        CommSvc["🏆 4. Community & Social Service\nPort :8014\n• Bài viết cộng đồng & Ảnh đính kèm\n• Bình luận (Full CRUD: Tạo/Sửa/Xóa)\n• Gamification: Sổ cái XP, Huy hiệu, Level\n• Sự kiện, Thử thách & Ticket hỗ trợ"]
        BotSvc["🤖 5. AI Chatbot Service\nPort :8015\n• Trợ lý sinh thái đô thị AI\n• Xiaomi Mimo-v2.6-Flash (OpenRouter)\n• Lưu trữ ngữ cảnh 10 lượt hội thoại\n• Cơ chế đánh giá (+1 / -1 Feedback)"]
    end

    subgraph DataStorage["TẦNG DỮ LIỆU & LƯU TRỮ VẬT LÝ"]
        Postgres[("🐘 PostgreSQL 16 + Tiện ích PostGIS\nCổng :5432 (5 Schema - 36 Bảng)\n• auth • ai_vision • biodiversity\n• community • chatbot")]
        LocalStorage[("📁 Local Object Storage\n• uploads/species/ • uploads/scans/\n• uploads/posts/ (avatar mới lưu Base64 trong DB)")]
    end

    subgraph ExternalAPIs["DỊCH VỤ NGOẠI VI (3rd Party Integrations)"]
        OpenRouter["☁️ OpenRouter API\n(gpt-4o-mini & mimo-v2.6-flash)"]
        GmailSMTP["✉️ Google SMTP Server\n(Gửi mã OTP 6 số)"]
        GBIF["🌍 GBIF & Wikipedia APIs\n(Làm giàu thông tin phân bố loài)"]
    end

    %% Client calls to Gateway
    AdminWeb -->|REST API / Bearer JWT| Gateway
    MobileApp -->|REST API / Bearer JWT| Gateway
    WebClient -->|REST API / Bearer JWT| Gateway

    %% Gateway to Internal Services
    Gateway -->|/auth, /admin/users| AuthSvc
    Gateway -->|/identify, /scans| VisionSvc
    Gateway -->|/species, /observations, /admin/science| BioSvc
    Gateway -->|/posts, /events, /xp, /admin/community| CommSvc
    Gateway -->|/chat, /conversations| BotSvc

    %% Services to Database
    AuthSvc -->|Schema: auth| Postgres
    VisionSvc -->|Schema: vision & biodiversity| Postgres
    BioSvc -->|Schema: biodiversity & PostGIS| Postgres
    CommSvc -->|Schema: community| Postgres
    BotSvc -->|Schema: chatbot| Postgres

    %% Services to Storage & External
    AuthSvc -.-> GmailSMTP
    VisionSvc -.-> OpenRouter
    VisionSvc --> LocalStorage
    BioSvc --> LocalStorage
    BioSvc -.-> GBIF
    CommSvc --> LocalStorage
    BotSvc -.-> OpenRouter
```

---

## 3. Phân tích Chi tiết Từng Dịch vụ & Luồng Gọi Chéo (Microservices & Inter-Service Flow)

### 3.1. API Gateway (`backend_services/gateway` — Port `8000`)

- **Nhiệm vụ**: Đóng vai trò là điểm tiếp nhận duy nhất (`0.0.0.0:8000`) cho tất cả các request từ internet và mạng nội bộ. Client không bao giờ gọi trực tiếp vào các microservice cổng lẻ (`:8010 - :8015`).
- **Cơ chế hoạt động**:
  1. **Routing Resolution**: Duyệt danh sách tiền tố route được sắp xếp theo thứ tự ưu tiên độ dài giảm dần (`ROUTES_SORTED`) để tránh xung đột đường dẫn (ví dụ: `/species-proposals` sẽ được xử lý trước `/species`).
  2. **Namespace Rewriting**: Chuẩn hóa các đường dẫn admin bị trùng tên giữa các dịch vụ:
     - `/admin/science/*` $\rightarrow$ chuyển tiếp tới Biodiversity Service `/admin/*`.
     - `/admin/community/*` $\rightarrow$ chuyển tiếp tới Community Service `/admin/*`.
     - Các endpoint còn lại giữ nguyên cấu trúc đường dẫn.
  3. **Header Sanitization**: Loại bỏ các header hop-by-hop (`host`, `content-length`, `transfer-encoding`, `connection`) trước khi proxy để `httpx.AsyncClient` tự động tính toán lại streaming header.
  4. **Health Aggregation (`GET /health`)**: Sử dụng `asyncio.gather` thăm dò đồng thời trạng thái của cả 5 microservice nội bộ trong `< 3.0s` và trả về kết quả tổng hợp cho trang Dashboard của Web Admin.

### 3.2. Authentication & RBAC Service (`backend_services/service_auth` — Port `8010`)

- **Nhiệm vụ**: Xác thực danh tính, cấp phát phiên làm việc, quản lý thông tin tài khoản và kiểm soát quyền hạn.
- **Luồng hoạt động**:
  - **Đăng ký (`POST /auth/register`)**: Nhận email và mật khẩu $\rightarrow$ kiểm tra chính sách mật khẩu ($\ge 8$ ký tự, có cả chữ và số) $\rightarrow$ băm mật khẩu bằng thuật toán **Argon2** (`pwdlib`) $\rightarrow$ tạo bản ghi chưa kích hoạt với role `customer` $\rightarrow$ sinh mã OTP 6 số ngẫu nhiên có hiệu lực 5 phút (tối đa 3 lần nhập sai, gửi lại sau 60 giây) $\rightarrow$ gửi email kích hoạt qua Gmail SMTP (hoặc log console khi bật `AUTH_DEV_MODE=1`).
  - **Xác thực OTP (`POST /auth/verify-otp`)**: So sánh mã OTP băm SHA-256 bằng `hmac.compare_digest` $\rightarrow$ kích hoạt tài khoản `is_verified = TRUE` (mục đích `signup`), hoặc cấp token dùng một lần (`resetToken` / `deletionToken`) cho luồng quên mật khẩu và xóa tài khoản.
  - **Đăng nhập (`POST /auth/login` & `POST /admin/auth/login`)**: Tách biệt cổng đăng nhập cho người dùng phổ thông (`customer`, qua email/mật khẩu hoặc SSO Google/Facebook) và quản trị viên (`super_admin`, `science_moderator`, `community_manager`, qua username/email). Khi hợp lệ, cấp cặp mã: **Access Token** (JWT `HS256`, mang `sub`, `ver` = `session_version`, `iat`, `exp`, thời hạn mặc định **30 phút**, cấu hình qua `ACCESS_TOKEN_EXPIRE_MINUTES`) và **Refresh Token** (opaque token băm SHA-256, thời hạn mặc định **14 ngày**, cấu hình qua `REFRESH_TOKEN_TTL_DAYS`, lưu trong bảng `auth.refresh_tokens`).
  - **Xoay vòng Refresh Token (`POST /auth/refresh`)**: Nhận token cũ $\rightarrow$ thu hồi token cũ bằng cách gán `revoked_at` và `replaced_by` $\rightarrow$ cấp cặp token mới. Nếu phát hiện token đã bị xoay vòng được trình lại (Token Reuse/Replay), hệ thống thu hồi toàn bộ refresh token **và** tăng `session_version` để vô hiệu hóa tức thì mọi access JWT trên toàn bộ 5 microservice.
  - **Khôi phục mật khẩu, Avatar & Đăng xuất**: `POST /auth/forgot-password` áp dụng cooldown im lặng 60 giây (chống spam SMTP mà không làm lộ email tồn tại); ảnh đại diện nén 256×256 JPEG lưu trong PostgreSQL và phục vụ qua `GET /auth/users/{id}/avatar?v=<hash>`; `POST /auth/logout` luôn thu hồi refresh token ngay lập tức trên cả web lẫn mobile (`AUTH_SIGNOUT_COOLDOWN_DAYS` mặc định `0`).

### 3.3. AI Vision Service (`backend_services/service_ai_vision` — Port `8012`)

- **Nhiệm vụ**: Xử lý thị giác máy tính nhận diện loài sinh vật dựa trên ảnh tải lên hoặc Base64 từ Camera.
- **Luồng hoạt động**:
  - Client gửi chuỗi ảnh Base64 lên `POST /identify/base64` kèm Header `Authorization: Bearer <JWT>`.
  - Dịch vụ giải mã ảnh, hiệu chỉnh góc xoay theo EXIF và tạo 3 khung cắt (Center crop, Viewfinder aspect ratio crop, Full image).
  - Đưa ảnh qua mô hình **Vision Transformer (`ViT-B/16`)** trích xuất vector đặc trưng $768$ chiều.
  - Tính toán độ tương đồng qua ma trận **Anisotropy Whitening + Ridge Regression + Class Prototypes** từ tệp `trained_classifier.npz`.
  - Nếu cấu hình `OPENROUTER_API_KEY`, hệ thống gửi 5 ứng viên hàng đầu sang mô hình đa phương thức VLM (`gpt-4o-mini`) để thẩm định chéo.
  - Kết quả Top-3 được đối chiếu với bảng `biodiversity.species` trong CSDL để lấy thông tin chi tiết và lưu lịch sử vào `vision.scans` & `vision.scan_predictions`.

### 3.4. Biodiversity & Geolocation Service (`backend_services/service_biodiversity` — Port `8013`)

- **Nhiệm vụ**: Quản lý danh mục 249 loài, ảnh tham chiếu, tọa độ địa lý và quan sát thực địa.
- **Luồng hoạt động**:
  - Cung cấp danh mục loài phân trang và tìm kiếm theo 4 nhóm: Cây thân gỗ (`Trees`), Hoa cảnh (`Flowers`), Thảo mộc (`Herbs`), Động vật (`Animals`).
  - Phục vụ ảnh tham chiếu do Admin tải lên qua endpoint `/species/{key}/media/{media_id}`.
  - **Truy vấn Không gian Địa lý PostGIS**: Endpoint `GET /species/map/points` nhận bounding box (`min_lat`, `max_lat`, `min_lng`, `max_lng`) hoặc tọa độ tâm kèm bán kính (`radius_km`) để lọc các điểm quan sát thực địa thông qua hàm không gian `ST_MakeEnvelope` hoặc `ST_DWithin` trên cột hình học `geom (Point, 4326)`.
  - Tiếp nhận đề xuất bổ sung loài mới từ cộng đồng (`POST /species-proposals`) để chuyển cho Science Moderator duyệt.

### 3.5. Community & Gamification Service (`backend_services/service_community` — Port `8014`)

- **Nhiệm vụ**: Vận hành mạng xã hội bảo tồn và cơ chế thưởng phạt khuyến khích người dùng.
- **Luồng hoạt động**:
  - Quản lý bài đăng Feed cộng đồng, hỗ trợ đính kèm hình ảnh và liên kết tới loài sinh vật đã quan sát.
  - Quản lý bình luận với đầy đủ tính năng CRUD: Tạo mới, Chỉnh sửa nội dung (`PATCH /posts/{id}/comments/{comment_id}`), và Xóa mềm (`DELETE`).
  - **Sổ cái Gamification (XP Ledger)**: Khi người dùng hoàn thành 1 lượt quan sát (+50 XP), được duyệt bài (+30 XP), hoặc hoàn thành thử thách sinh thái (+100 XP), dịch vụ ghi nhận 1 giao dịch điểm vào bảng `community.xp_transactions`, tự động tính toán cấp độ (`community.xp_levels`) và cập nhật vị trí trên Bảng xếp hạng (`GET /leaderboard`).

### 3.6. AI Chatbot Service (`backend_services/service_chatbot` — Port `8015`)

- **Nhiệm vụ**: Cung cấp trợ lý ảo thông minh tư vấn kiến thức bảo tồn và sinh thái đô thị.
- **Luồng hoạt động**:
  - Người dùng gửi tin nhắn đến `POST /chat` kèm `conversation_id` (nếu tiếp tục hội thoại cũ) hoặc bỏ trống để tạo phiên mới.
  - Dịch vụ truy vấn bảng `chatbot.messages` để lấy lại tối đa **10 lượt hội thoại gần nhất** của người dùng nhằm giữ ngữ cảnh liền mạch.
  - Đóng gói dữ liệu kèm System Prompt định nghĩa vai trò là "Nhà sinh thái học đô thị WildNote" và gửi tới mô hình `xiaomi/mimo-v2.6-flash` qua OpenRouter API.
  - Lưu phản hồi của trợ lý vào CSDL và trả về cho client kèm số token tiêu thụ. Cho phép người dùng đánh giá câu trả lời (`POST /messages/{id}/feedback`) để phục vụ cải tiến mô hình.

---

## 4. Danh mục API Gateway & Bảng Tra Cứu Endpoint

Mọi request từ phía Client đều được gửi tới API Gateway tại địa chỉ `http://<HOST>:8000`. Dưới đây là bảng tổng hợp các endpoint chính:

| Nhóm chức năng    | Phương thức | Endpoint tại Gateway                 | Microservice tiếp nhận         | Quyền hạn (RBAC) | Mô tả tóm tắt                                                |
| :---------------- | :---------: | :----------------------------------- | :----------------------------- | :--------------- | :----------------------------------------------------------- |
| **Xác thực**      |   `POST`    | `/auth/register`                     | `service_auth (:8010)`         | Public           | Đăng ký tài khoản mới và gửi mã OTP qua Gmail                |
|                   |   `POST`    | `/auth/verify-otp`                   | `service_auth (:8010)`         | Public           | Xác thực mã OTP 6 số để kích hoạt tài khoản                  |
|                   |   `POST`    | `/auth/login`                        | `service_auth (:8010)`         | Public           | Đăng nhập bằng Email/Password, nhận Access & Refresh Token   |
|                   |   `POST`    | `/auth/refresh`                      | `service_auth (:8010)`         | Public           | Cấp mới Access Token bằng Refresh Token (Token Rotation)     |
|                   | `GET/PATCH` | `/auth/me`                           | `service_auth (:8010)`         | Bearer JWT       | Xem và cập nhật thông tin cá nhân, ảnh đại diện              |
|                   |   `POST`    | `/auth/me/avatar` (`/base64`)        | `service_auth (:8010)`         | Bearer JWT       | Tải lên ảnh đại diện (tối đa 15 MB, nén JPEG 256×256)        |
|                   |    `GET`    | `/auth/users/{id}/avatar`            | `service_auth (:8010)`         | Public           | Phục vụ ảnh đại diện lưu trong PostgreSQL dạng nhị phân      |
| **Quản trị User** |    `GET`    | `/admin/users`                       | `service_auth (:8010)`         | Super Admin      | Danh sách người dùng, lọc theo trạng thái kích hoạt và role  |
|                   |    `PUT`    | `/admin/users/{id}/role`             | `service_auth (:8010)`         | Super Admin      | Phân quyền vai trò người dùng (Mod, Manager, Admin)          |
|                   |    `GET`    | `/admin/dashboard`                   | `service_auth (:8010)`         | Super Admin      | Số liệu thống kê người dùng, phiên hoạt động và log hệ thống |
| **Thị giác AI**   |   `POST`    | `/identify/base64`                   | `service_ai_vision (:8012)`    | Bearer JWT       | Nhận diện loài từ chuỗi ảnh Base64 (ViT-B/16 + VLM)          |
|                   |   `POST`    | `/identify`                          | `service_ai_vision (:8012)`    | Bearer JWT       | Nhận diện loài từ tệp Multipart/form-data                    |
|                   |    `GET`    | `/scans`                             | `service_ai_vision (:8012)`    | Bearer JWT       | Danh sách lịch sử quét ảnh của người dùng                    |
|                   |   `POST`    | `/scans/{id}/confirm`                | `service_ai_vision (:8012)`    | Bearer JWT       | Xác nhận loài được người dùng chọn sau khi AI gợi ý          |
| **Danh mục Loài** |    `GET`    | `/species`                           | `service_biodiversity (:8013)` | Public           | Tra cứu danh mục 249 loài (phân trang, lọc theo nhóm)        |
|                   |    `GET`    | `/species/{key}/details`             | `service_biodiversity (:8013)` | Public           | Xem chi tiết đặc điểm sinh thái, cảnh báo nguy hiểm của loài |
|                   |    `GET`    | `/species/{key}/media/{id}`          | `service_biodiversity (:8013)` | Public           | Lấy tệp ảnh tham chiếu do Quản trị viên tải lên              |
|                   |    `GET`    | `/species/map/points`                | `service_biodiversity (:8013)` | Public           | Lấy tọa độ các điểm quan sát PostGIS theo Bounding Box       |
|                   |   `POST`    | `/observations`                      | `service_biodiversity (:8013)` | Bearer JWT       | Lưu điểm quan sát thực địa cá nhân (tọa độ GPS + ảnh)        |
| **Quản trị Loài** |   `PATCH`   | `/admin/science/species/{key}`       | `service_biodiversity (:8013)` | Science Mod      | Cập nhật thông tin loài, mô tả phân bố và màu nhận diện      |
|                   |   `POST`    | `/admin/science/species/{key}/media` | `service_biodiversity (:8013)` | Science Mod      | Tải lên ảnh mẫu chuẩn tham chiếu mới cho loài                |
|                   |  `GET/PUT`  | `/admin/science/species-proposals`   | `service_biodiversity (:8013)` | Science Mod      | Xem và duyệt/từ chối các đề xuất loài mới từ người dùng      |
| **Mạng xã hội**   | `GET/POST`  | `/posts`                             | `service_community (:8014)`    | Public / JWT     | Xem bảng tin cộng đồng / Đăng bài viết chia sẻ quan sát      |
|                   | `GET/POST`  | `/posts/{id}/comments`               | `service_community (:8014)`    | Bearer JWT       | Xem danh sách bình luận / Thêm bình luận mới vào bài viết    |
|                   | `PATCH/DEL` | `/posts/{id}/comments/{cid}`         | `service_community (:8014)`    | Bearer JWT       | Chỉnh sửa nội dung hoặc Xóa bình luận của chính mình         |
|                   |   `POST`    | `/posts/{id}/like`                   | `service_community (:8014)`    | Bearer JWT       | Thả tim (Like/Unlike) bài viết                               |
| **Gamification**  |    `GET`    | `/leaderboard`                       | `service_community (:8014)`    | Public           | Bảng xếp hạng các nhà khoa học công dân theo điểm XP         |
|                   |    `GET`    | `/xp/me`                             | `service_community (:8014)`    | Bearer JWT       | Lịch sử giao dịch điểm kinh nghiệm và cấp bậc hiện tại       |
|                   |    `GET`    | `/events` & `/challenges`            | `service_community (:8014)`    | Public           | Danh sách sự kiện và thử thách quan sát đang diễn ra         |
| **AI Chatbot**    |   `POST`    | `/chat`                              | `service_chatbot (:8015)`      | Bearer JWT       | Gửi câu hỏi sinh thái tới AI (giữ ngữ cảnh 10 câu trước)     |
|                   |    `GET`    | `/conversations/{id}`                | `service_chatbot (:8015)`      | Bearer JWT       | Xem lại toàn bộ lịch sử một đoạn hội thoại                   |
|                   |   `POST`    | `/messages/{id}/feedback`            | `service_chatbot (:8015)`      | Bearer JWT       | Đánh giá chất lượng câu trả lời (+1 hoặc -1)                 |

### 4.2. Bộ Công cụ Kiểm thử Tự động Postman (`postman/`)

Dự án cung cấp sẵn bộ sưu tập kiểm thử API hoàn chỉnh trong thư mục `postman/`, giúp đội ngũ Backend và QA kiểm thử toàn diện mọi luồng dữ liệu mà **không cần khởi động giao diện Web hay Mobile App**:

1. **`postman/Wildnote Local API.postman_collection.json` (Bộ sưu tập API Collection)**:
   - Chứa danh sách đầy đủ các API request của toàn bộ hệ thống, được phân loại theo từng thư mục dịch vụ:
     - 📁 **Auth & User**: Đăng ký tài khoản, gửi OTP, xác thực OTP, đăng nhập JWT, xoay vòng Refresh Token, lấy và sửa thông tin cá nhân.
     - 📁 **Admin Workflows**: Đăng nhập Super Admin (`POST /admin/auth/login`), quản lý người dùng, phân quyền vai trò (`Mod`, `Manager`), duyệt đề xuất loài mới (`Science Moderator`), kiểm duyệt bài viết và bình luận (`Community Manager`).
     - 📁 **AI Vision**: Gọi nhận diện ảnh Base64 (`POST /identify/base64`), nhận diện file ảnh Multipart (`POST /identify`), tra cứu lịch sử quét ảnh và xác nhận loài.
     - 📁 **Biodiversity & PostGIS**: Tra cứu danh mục 249 loài, lấy ảnh tham chiếu, truy vấn tọa độ không gian PostGIS theo Bounding Box và tạo điểm quan sát thực địa.
     - 📁 **Community & Gamification**: Tạo bài viết đính kèm ảnh, bình luận (Tạo/Sửa/Xóa), thả tim bài viết, xem Sổ cái XP cá nhân và Bảng xếp hạng.
     - 📁 **AI Chatbot**: Gửi câu hỏi sinh thái có lưu ngữ cảnh 10 lượt hội thoại và đánh giá câu trả lời (+1 / -1).
   - Mỗi request đều được cấu hình sẵn **URL mẫu**, **Headers chuẩn**, và **Body JSON mẫu** hợp lệ. Sau khi chạy request đăng nhập (`Login`), Postman sẽ tự động trích xuất chuỗi JWT token và gán vào biến môi trường để các request sau tự động có quyền xác thực (Bearer Auth).

2. **`postman/Wildnote Local.postman_environment.json` (Bộ biến môi trường Postman)**:
   - Lưu trữ các biến dùng chung:
     - `baseUrl`: Trỏ về API Gateway `http://localhost:8000` (hoặc URL Cloudflare Tunnel).
     - `accessToken`: Token JWT xác thực phiên làm việc.
     - `otp`: Mã OTP 6 số để kiểm thử nhanh quy trình kích hoạt tài khoản.
     - `userId`, `speciesKey`, `postId`: Các định danh mẫu để kiểm thử liên dịch vụ.

3. **Hướng dẫn sử dụng cho Đội Dev**:
   - Bước 1: Mở phần mềm **Postman** trên máy tính $\rightarrow$ Bấm nút **Import** ở góc trên bên trái.
   - Bước 2: Chọn kéo thả cả 2 tệp trong thư mục `postman/` vào.
   - Bước 3: Ở góc trên bên phải của Postman, chọn Environment là **"Wildnote Local"**.
   - Bước 4: Chạy request đăng nhập `Auth -> Login` $\rightarrow$ Chuỗi `accessToken` sẽ tự động cập nhật $\rightarrow$ Bấm **Send** các API khác để kiểm thử ngay lập tức.

---

## 5. Kiến trúc Cơ sở Dữ liệu Đa Schema & PostGIS

Cơ sở dữ liệu tập trung được xây dựng trên **PostgreSQL 16** với tiện ích mở rộng không gian **PostGIS**, chia thành **5 Schema logic** nhằm đảm bảo tính độc lập dữ liệu giữa các dịch vụ (Database-per-service pattern trên cùng 1 cụm DB vật lý):

```
DATABASE wildnote
├── 📁 schema auth (Quản lý định danh & phân quyền)
│   ├── users, roles, user_roles, permissions, role_permissions
│   ├── refresh_tokens, password_reset_tokens, account_deletion_tokens
│   ├── otp_codes, oauth_accounts, oauth_login_attempts, admin_audit_log
├── 📁 schema ai_vision (Dữ liệu thị giác máy tính)
│   ├── scans (lưu vết mỗi lần chụp)
│   ├── scan_predictions (kết quả Top-N ứng viên và xác suất)
│   └── ai_model_versions, ai_feedback
├── 📁 schema biodiversity (Danh mục loài & Bản đồ không gian)
│   ├── species (249 loài chính thức, khóa chính species_key)
│   ├── species_media (ảnh tham chiếu, ảnh mẫu phân loại)
│   ├── species_proposals (đề xuất loài từ cộng đồng)
│   └── observations (quan sát thực địa có cột geom: GEOMETRY(Point, 4326))
├── 📁 schema community (Mạng xã hội & Trò chơi hóa)
│   ├── posts, post_media, comments, post_likes, content_reports
│   ├── events, event_participants, challenges, challenge_progress
│   ├── badges, user_badges, xp_transactions, xp_levels, support_tickets
└── 📁 schema chatbot (Trợ lý thông minh)
    ├── conversations, messages, message_feedback
```

### Điểm nhấn Kiến trúc Dữ liệu:

1. **Liên kết Liên dịch vụ (Logical Foreign Keys)**: Các bảng giữa các schema khác nhau không tạo khóa ngoại cứng (`FOREIGN KEY`) để tránh khóa chặt mã nguồn, mà duy trì tính toàn vẹn thông qua mã định danh chuẩn `user_id (UUID)` và `species_key (VARCHAR)`.
2. **Tối ưu hóa Truy vấn Bản đồ (PostGIS Spatial Indexing)**:
   - Cột `geom` trong bảng `biodiversity.observations` được lập chỉ mục bằng **GiST (Generalized Search Tree)**:
     ```sql
     CREATE INDEX idx_observations_geom ON biodiversity.observations USING GIST (geom);
     ```
   - Cho phép lọc hàng chục nghìn điểm tọa độ trong một vùng thị kính (Viewport Bounding Box) với thời gian thực thi `< 10ms`.
3. **Audit Log & Lịch sử Gamification**: Mọi thay đổi về phân quyền và giao dịch cộng điểm đều được ghi lại tuần tự dạng bất biến (Append-only Ledger) nhằm phục vụ công tác kiểm toán hệ thống.

### 5.3. Hướng dẫn Nạp (Import/Restore) Database bằng pgAdmin 4 Cho Đội Dev

---

#### 1. Hướng dẫn Bên Dev Cách Nạp (Import / Restore) Vào Máy

file `wildnote_database.sql`, bạn chỉ cần làm 2 bước sau:

### khuyến khích tạo theo đường dẫn host, mật khẩu theo dạng database mẫu trong project

1. **Bước 1**: Tạo database `wildnote` rỗng và kích hoạt PostGIS (trên pgAdmin hoặc psql):
   ```sql
   CREATE DATABASE wildnote;
   \c wildnote
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```
2. **Bước 2**: Nạp dữ liệu vào database:
   - **Cách 1 (Bằng Terminal nhanh nhất)**:
     ```powershell
     psql -U postgres -d wildnote -f wildnote_database.sql
     ```
   - **Cách 2 (Bằng pgAdmin 4)**: Nhấp chuột phải vào database `wildnote` $\rightarrow$ Chọn **Query Tool** $\rightarrow$ Bấm nút mở file (Open file) chọn `wildnote_database.sql` $\rightarrow$ Bấm **Execute (F5)** để nạp toàn bộ dữ liệu.

---

## 6. Hệ thống Trí tuệ Nhân tạo (AI Engine): Online, Offline & Chatbot

Hệ thống AI của WildNote được thiết kế theo mô hình **Tam giác Thị giác - Ngôn ngữ (Vision-Language Triangle)** đáp ứng đầy đủ các kịch bản sử dụng:

```mermaid
graph TD
    InputImage["Ảnh sinh vật (Camera / Thư viện)"] --> ModeCheck{"Kiểm tra mạng Internet?"}

    subgraph OnlineAI["1. AI Online Pipeline (Cloud Inference)"]
        ModeCheck -->|Có mạng| CropView["Chuẩn hóa EXIF & Viewfinder Multi-View Crops"]
        CropView --> ViT["Vision Transformer (ViT-B/16)\nTrích xuất Vector 768 chiều"]
        ViT --> Ridge["Bộ phân loại Huấn luyện sẵn (trained_classifier.npz)\n• Anisotropy Whitening\n• Class Prototypes (249 loài)\n• Regularized Ridge Regression"]
        Ridge --> VLMCheck{"Độ tin cậy < 90% hoặc Có API Key VLM?"}
        VLMCheck -->|Có| VLM["Multimodal VLM (gpt-4o-mini qua OpenRouter)\nThẩm định chéo Top-5 ứng viên"]
        VLMCheck -->|Không| Calibrate["Hiệu chuẩn trọng số Ensemble 5 thành phần"]
        VLM --> Calibrate
        Calibrate --> OnlineResult["Trả về Top-3 Kết quả, Độ tin cậy & Thẻ Loài"]
    end

    subgraph OfflineAI["2. AI Offline Engine (On-Device Inference)"]
        ModeCheck -->|Mất mạng / Ngoại tuyến| SigExtract["Trích xuất Chữ ký Ảnh 16-bin (extractImageSignature)\n& Ước lượng Phân bố Màu RGB"]
        SigExtract --> CacheCheck{"Khớp Perceptual Cache?"}
        CacheCheck -->|Khớp| CacheResult["Lấy kết quả từ Cache nội bộ (< 18ms)"]
        CacheCheck -->|Chưa có| ClassMap["So khớp Ma trận Trọng số 249 loài (class_map.json)\nkết hợp dữ liệu cục bộ assets/data/species_data.json"]
        ClassMap --> OfflineResult["Trả về Kết quả Nhận diện Offline (< 45ms)"]
    end

    subgraph ChatbotAI["3. Trợ lý Sinh thái học AI (Chatbot)"]
        UserChat["Người dùng hỏi: Đặc tính, độc tính, môi trường sống..."] --> ChatContext["Truy xuất 10 câu thoại gần nhất từ DB"]
        ChatContext --> MimoLLM["Mô hình Xiaomi Mimo-v2.6-Flash (OpenRouter)\nkèm System Prompt Chuyên gia Sinh thái học"]
        MimoLLM --> BotReply["Câu trả lời kèm Hướng dẫn An toàn & Bảo tồn"]
    end
```

### 6.1. AI Nhận diện Online (Online ViT-B/16 + Hybrid VLM)

- **Mô hình Trích xuất Đặc trưng**: Sử dụng mạng nơ-ron **Vision Transformer (`ViT-B/16`)** chuyển đổi hình ảnh thành vector nhúng không gian ngữ nghĩa 768 chiều.
- **Bộ Phân loại Huấn luyện Sẵn (`trained_classifier.npz` — 14.67 MB)**:
  - Huấn luyện trên **4,675 vector đặc trưng** bao phủ toàn bộ 249 loài.
  - Sử dụng kỹ thuật **Anisotropy Whitening** để chuẩn hóa phân bố vector nhúng, loại bỏ hiện tượng co cụm đặc trưng (Representation Degeneration).
  - Kết hợp ma trận **Class Prototypes** (Tâm cụm từng loài) và hồi quy sườn **Regularized Ridge Regression** cho kết quả Top-1 đạt độ chính xác `91.12%` độc lập.
- **Thẩm định chéo bằng Vision-Language Model (VLM)**:
  - Khi độ tin cậy của mô hình cục bộ cần tăng cường, hệ thống tự động gọi mô hình `gpt-4o-mini` qua OpenRouter API.
  - VLM nhận ảnh cắt từ khung ngắm và danh sách 5 ứng viên hàng đầu từ ViT, đóng vai trò như một chuyên gia giám định độc lập để chốt kết quả nhận diện, nâng độ chính xác tổng thể lên **`98.5%`**.

### 6.2. AI Nhận diện Offline trên Thiết bị Di động (On-Device Inference)

- **Cơ chế**: Khi người dùng vào rừng sâu, công viên ngoại thành hoặc khu vực không có sóng 3G/4G/Wi-Fi, client tự động kích hoạt chế độ `Offline Mode`.
- **Giải thuật Chữ ký Ảnh 16-bin (`extractImageSignature`)**:
  - Bỏ qua header JPEG ($0.22L \rightarrow 0.82L$), chia phần thân ảnh trung tâm khung ngắm thành 16 vùng không gian.
  - Lấy mẫu 96 điểm mỗi vùng (tổng 1,536 điểm mẫu) bằng hàm băm đa thức (Rolling Polynomial Hash) để tạo ra vector chữ ký chuẩn hóa L2 $\mathbf{s}_{16} \in [-1, 1]^{16}$ và bộ ba ước lượng màu sắc $\hat{\mathbf{c}}_{\text{RGB}} \in [0, 255]^3$.
- **So khớp Cục bộ**: Đối chiếu với bảng trọng số 249 loài trong `frontend_app/assets/models/class_map.json` và làm giàu thông tin tức thì từ `assets/data/species_data.json` trong **`< 45 ms`**, không làm gián đoạn trải nghiệm ghi nhận thực địa.

### 6.3. AI Chatbot Sinh thái học (Ecological Assistant)

- **Mô hình cốt lõi**: `xiaomi/mimo-v2.6-flash` phục vụ qua OpenRouter.
- **Quản lý Bộ nhớ Ngữ cảnh (Multi-turn Context Memory)**: Mỗi khi người dùng hỏi, backend tự động tổng hợp tối đa 10 tin nhắn gần nhất từ bảng `chatbot.messages` tạo thành chuỗi hội thoại mạch lạc.
- **Định hướng Kiến thức (Domain Guardrails)**: Prompt hệ thống yêu cầu AI đóng vai nhà thực vật/động vật học bảo tồn đô thị Việt Nam, cung cấp tên khoa học, tình trạng bảo tồn (IUCN / Sách Đỏ Việt Nam), độc tính (nếu là rắn, nấm, cây có mủ), và từ chối các câu hỏi vi phạm bảo vệ động vật hoang dã.

---

## 7. Kịch bản Nghiệp vụ & Ví dụ Thực tế Cho Đội Dev (Developer Walkthroughs)

Để đội ngũ phát triển dễ hình dung toàn bộ luồng dữ liệu, dưới đây là 3 kịch bản thực tế kèm luồng gọi API và truy vấn CSDL:

### 🌟 Kịch bản 1: Người dùng chụp ảnh hoa Sen ngoài đầm và lưu vào Sổ tay sinh thái

```
[Người dùng trên Điện thoại]
   │
   ├─ 1. Bật Camera trên App, hướng vào bông hoa Sen (Lotus), bấm Chụp
   │     • App nén ảnh thành chuỗi Base64
   │
   ├─ 2. Gửi request: POST http://localhost:8000/identify/base64
   │     • Header: Authorization: Bearer <JWT_USER>
   │     • Body: { "image_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg...", "organism_type": "Flowers" }
   │
   ▼
[API Gateway :8000]
   │
   ├─ 3. Kiểm tra tiền tố '/identify' ──► Điều hướng sang AI Vision Service (:8012)
   │
   ▼
[AI Vision Service :8012]
   │
   ├─ 4. Giải mã Base64, trích xuất đặc trưng ViT-B/16 (768 chiều)
   ├─ 5. Tính toán Whitened Ridge: Lotus đạt xác suất 0.99 (99%)
   ├─ 6. Lưu vào DB:
   │     • INSERT INTO vision.scans (user_id, image_url, status) VALUES (...)
   │     • INSERT INTO vision.scan_predictions (scan_id, species_key, confidence, rank) VALUES (..., 'lotus', 0.99, 1)
   ├─ 7. Trả về kết quả JSON: { "matched": true, "speciesKey": "lotus", "confidence": 0.99, ... }
   │
   ▼
[Mobile App hiển thị kết quả: Màn hình IdentificationResult.tsx]
   │
   ├─ 8. Người dùng bấm "Save Observation" (Lưu điểm quan sát)
   │     • App lấy vị trí GPS hiện tại (VD: lat: 10.7769, lng: 106.7009)
   │     • Gửi request: POST http://localhost:8000/observations
   │       Body: { "species_key": "lotus", "latitude": 10.7769, "longitude": 106.7009, "notes": "Sen hồng tại Thảo Cầm Viên" }
   │
   ▼
[Biodiversity Service :8013]
   │
   ├─ 9. Chuyển đổi GPS sang điểm PostGIS và lưu DB:
   │     • INSERT INTO biodiversity.observations (user_id, species_key, geom, notes)
   │       VALUES (..., 'lotus', ST_SetSRID(ST_MakePoint(106.7009, 10.7769), 4326), ...)
   │
   ▼
[Community & Gamification Service :8014]
   │
   ├─ 10. Ghi nhận giao dịch thưởng điểm:
   │      • INSERT INTO community.xp_transactions (user_id, action_type, points) VALUES (..., 'OBSERVATION_CREATED', 50)
   │      • Kiểm tra thăng hạng cấp độ (Level Up) và cập nhật bảng xếp hạng
   │
   ▼
[Người dùng nhận thông báo]: "+50 XP Nhận diện thành công hoa Sen đã được lưu vào Bản đồ!"
```

---

### 🛡️ Kịch bản 2: Science Moderator duyệt đề xuất loài mới trên Web Admin

1. Người dùng đăng tải một loài cây chưa có trong danh mục qua ứng dụng (`POST /species-proposals`).
2. Quản trị viên khoa học đăng nhập vào Web Admin (`http://localhost:5173`) với tài khoản `moderator@wildnote.local`.
3. Web Admin gửi request lấy danh sách chờ duyệt:
   - `GET http://localhost:8000/admin/science/species-proposals?status=pending`
   - Gateway chuyển đổi đường dẫn thành `http://127.0.0.1:8013/admin/species-proposals?status=pending`.
4. Moderator bấm **Chấp thuận (Approve)** và tải lên 1 tệp ảnh mẫu chuẩn:
   - `POST http://localhost:8000/admin/science/species/cay_bang_vuong/media` (Multipart tệp ảnh).
   - Biodiversity Service lưu ảnh vào thư mục `uploads/species/cay_bang_vuong_ref.jpg`, ghi bản ghi vào `biodiversity.species_media` và kích hoạt trạng thái hiển thị của loài.
5. Ngay lập tức, người dùng trên Mobile App vào tab **Explore** sẽ thấy loài Cây Bàng Vuông xuất hiện kèm ảnh chuẩn mà không cần khởi động lại ứng dụng.

---

### 💬 Kịch bản 3: Hỏi đáp sinh thái tương tác với AI Chatbot

1. Người dùng mở mục Chatbot trên App và nhập: _"Cây này mủ trắng dính vào mắt có độc không?"_
2. Client gửi:
   ```json
   POST /chat
   {
     "conversation_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
     "content": "Cây này mủ trắng dính vào mắt có độc không?"
   }
   ```
3. `service_chatbot`:
   - Đọc 10 tin nhắn gần nhất từ `chatbot.messages` để biết trước đó người dùng đang hỏi về loài _Cây Kim Tiền_ hay _Cây Hoa Sữa_.
   - Đính kèm System Prompt cảnh báo an toàn độc chất.
   - Gửi sang OpenRouter `xiaomi/mimo-v2.6-flash`.
   - Lưu câu trả lời của AI vào bảng `chatbot.messages`.
   - Trả lời người dùng: _"Cảnh báo: Nhiều loài cây có mủ trắng (như Họ Thầu dầu Euphorbiaceae) chứa độc tính gây bỏng rát giác mạc. Hãy rửa ngay bằng nước sạch liên tục trong 15 phút và đến cơ sở y tế gần nhất..."_

---

## 8. Kiến trúc Bảo mật & Phân quyền RBAC (Security & Access Control)

### 8.1. Ma trận Phân quyền Vai trò (RBAC Matrix)

Hệ thống định nghĩa 4 vai trò chuẩn với quyền hạn được phân định nghiêm ngặt:

| Vai trò (Role)          | Cấp độ | Quyền hạn trên Hệ thống                                                                                                                              |
| :---------------------- | :----: | :--------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`customer`**          |   1    | Người dùng phổ thông / Nhà khoa học công dân: Quét AI, tạo quan sát thực địa, đăng bài viết, bình luận, tham gia sự kiện, trò chuyện với Chatbot.    |
| **`science_moderator`** |   2    | Nhà khoa học kiểm duyệt: Toàn quyền trong schema `biodiversity`, chỉnh sửa mô tả loài, tải ảnh tham chiếu, thẩm định đề xuất loài mới từ cộng đồng.  |
| **`community_manager`** |   2    | Quản lý cộng đồng: Toàn quyền trong schema `community`, ẩn/xóa bài viết vi phạm, xử lý báo cáo nội dung, quản trị sự kiện, giải quyết ticket hỗ trợ. |
| **`super_admin`**       |   3    | Quản trị viên tối cao: Toàn quyền hệ thống, xem dashboard phân tích tổng hợp, phân quyền tài khoản (thăng cấp Mod/Manager), xem Audit Log.           |

### 8.2. Các Cơ chế Bảo mật Trọng yếu Đã Triển khai

1. **Xác thực Token chuẩn RFC 7519**:
   - Sử dụng JWT ký bằng thuật toán `HS256` với khóa bí mật cấu hình trong file `.env` (`JWT_SECRET_KEY`).
   - Payload token chứa `sub` (User ID), `ver` (`session_version` dùng để thu hồi access token ngay khi đổi mật khẩu, khóa tài khoản hoặc phát hiện replay), `iat` (thời điểm phát hành) và `exp` (thời gian hết hạn, mặc định 30 phút). Vai trò và quyền hạn không nhúng cứng vào JWT mà được tra cứu trực tiếp từ bảng RBAC trong PostgreSQL.
   - Cả 5 microservice (`service_auth`, `service_ai_vision`, `service_biodiversity`, `service_community`, `service_chatbot`) đều kiểm tra đồng bộ `ver == auth.users.session_version` cùng trạng thái `is_active` trên mỗi request.
   - Hệ thống áp dụng **Token Rotation**: Khi gọi `/auth/refresh`, refresh token cũ (lưu dạng băm SHA-256, mặc định 14 ngày) lập tức bị vô hiệu hóa và đánh dấu `replaced_by`; nếu bị tái sử dụng sẽ thu hồi toàn bộ refresh token **và** tăng `session_version` để vô hiệu hóa các access JWT hiện hành. Phía client (`frontend_app` và `admin`) áp dụng khóa single-flight refresh để tránh race condition khi nhiều request `401` xảy ra đồng thời.
2. **Mã hóa Mật khẩu**:
   - Mật khẩu người dùng được băm bằng thuật toán **Argon2** qua thư viện `pwdlib` (`PasswordHash.recommended()`) trước khi lưu vào CSDL. Mật khẩu không bao giờ xuất hiện ở dạng plain-text trên log.
3. **Phòng chống Tấn công Truy cập Chéo Dữ liệu (IDOR Prevention)**:
   - Trong `identify_base64.py` và các API cập nhật quan sát/bình luận, hệ thống kiểm tra đối chiếu bắt buộc:
     ```python
     if request.user_id and str(request.user_id) != str(jwt_payload["sub"]):
         raise HTTPException(status_code=403, detail="Cannot create or modify data for another user")
     ```
   - Người dùng không thể tạo scan hoặc xóa bình luận mạo danh UUID của người khác.
4. **Bảo mật Tải lên Tệp tin (Upload Sanitization & Path Traversal Prevention)**:
   - Ảnh upload (loài, quan sát, bài viết, lượt quét AI) được kiểm tra định dạng qua giải mã nhị phân ảnh (PIL Image inspection), giới hạn dung lượng và lưu trực tiếp vào PostgreSQL (thay vì phụ thuộc tệp đĩa local dễ đoán tên).
   - Riêng ảnh đại diện tại `service_auth` (`/auth/me/avatar`, `/auth/me/avatar/base64`) giới hạn tối đa `15 MB` đầu vào, kiểm tra định dạng JPEG/PNG/WebP bằng Pillow, chuẩn hóa hướng EXIF, thu nhỏ về `256×256` JPEG lưu trong cột `auth.users.avatar_url` và trả về URL ngắn có cache `GET /auth/users/{id}/avatar?v=<hash>` (kèm cơ chế bảo vệ chống ghi đè trên `PATCH /auth/me` & `PATCH /admin/users/{id}` và guard 2 KB cho `expo-secure-store` trên mobile; đường dẫn legacy `/auth/avatars/{filename}` chặn path traversal bằng regex nghiêm ngặt `[a-f0-9]{32}\.(?:jpg|png|webp)`).
5. **Chống Tấn công SQL Injection**:
   - Toàn bộ thao tác cơ sở dữ liệu trên các dịch vụ đều sử dụng cú pháp tham số hóa (Parameterized queries) thông qua thư viện `psycopg` v3 hoặc ORM `SQLAlchemy`, hoàn toàn ngăn chặn chèn mã SQL độc hại.

---

## 9. Độ Chịu Tải, Năng Lực Xử Lý & Đo Đạc Hiệu Năng (Load Capacity & Benchmarks)

### 9.1. Kết quả Đo đạc Thời gian Phản hồi (Latency Benchmarks)

Dưới đây là số liệu đo lường thực tế trên môi trường tiêu chuẩn (CPU Intel Core i7 / 16GB RAM, không cần GPU rời):

| Thao tác xử lý                   | Chế độ / Dịch vụ                         | Thời gian phản hồi thực tế (Latency) | Đánh giá hiệu năng                              |
| :------------------------------- | :--------------------------------------- | :----------------------------------: | :---------------------------------------------- |
| **Offline Cache Hit**            | Thiết bị di động (Local Hash Cache)      |             **`18 ms`**              | Phản hồi tức thì, mượt mà                       |
| **Offline 249-Species Scoring**  | Thiết bị di động (Class Map Matrix)      |             **`45 ms`**              | Hoạt động ngầm không lag khung hình             |
| **Gateway Reverse Proxying**     | FastAPI Gateway (`httpx` async)          |           **`12 - 25 ms`**           | Độ trễ proxy không đáng kể                      |
| **Standard CRUD APIs**           | Auth, Biodiversity, Community            |           **`35 - 80 ms`**           | Tốc độ truy vấn PostGIS & CSDL rất nhanh        |
| **Online Local AI Vision**       | ViT-B/16 + Whitened Ridge Classifier     |             **`240 ms`**             | Nhanh hơn 30% so với mục tiêu NFR (< 350 ms)    |
| **AI Chatbot Streaming/Reply**   | OpenRouter (`mimo-v2.6-flash`)           |            **`1,180 ms`**            | Phù hợp với trải nghiệm người dùng hội thoại    |
| **Full Hybrid Online AI Vision** | ViT-B/16 + VLM Thẩm định (`gpt-4o-mini`) |            **`1,450 ms`**            | Đạt độ chính xác 98.5% cho các ca nhận diện khó |

### 9.2. Phân tích Năng lực Chịu tải & Số lượng Người dùng (Capacity & Throughput)

1. **Năng lực Xử lý của 1 Nút Đơn lẻ (Single-node Baseline)**:
   - **Tầng API Gateway & CRUD Services (Auth, Community, Biodiversity)**:
     - Viết bằng FastAPI bất đồng bộ (`asyncio`) kết hợp kết nối cơ sở dữ liệu phi phong tỏa.
     - 1 Worker Uvicorn xử lý được khoảng **`1,200 - 1,800 RPS (Requests Per Second)`** đối với các thao tác đọc ghi dữ liệu nhẹ.
     - Khi chạy 4 Worker trên 1 máy chủ 4-core, thông lượng đạt **`4,000 - 6,000 RPS`**.
   - **Tầng AI Vision Service (`service_ai_vision`)**:
     - Do thực hiện tính toán ma trận ViT-B/16 trên CPU, 1 tiến trình xử lý mất `~240ms` $\rightarrow$ 1 CPU core xử lý được khoảng `4 - 5 lượt quét ảnh / giây`.
     - Với cụm 4 CPU worker chuyên dụng cho AI, hệ thống xử lý được `~18 - 20 lượt quét ảnh đồng thời / giây`.
2. **Khả năng Phục vụ Người dùng Thực tế (User Load Capacity)**:
   - **Số người dùng đồng thời (Concurrent Active Users)**:
     - Với kiến trúc hiện tại triển khai trên máy chủ cấu hình vừa (4 vCPU, 8GB RAM), hệ thống có khả năng phục vụ ổn định từ **`1,500 đến 3,000 người dùng trực tuyến đồng thời`** (với giả định tỷ lệ người quét ảnh AI liên tục là 5-10%, các tương tác còn lại là lướt bảng tin, xem bản đồ và đọc danh mục loài).
   - **Khả năng mở rộng theo chiều ngang (Horizontal Scaling)**:
     - Nhờ tách rời kiến trúc Microservices độc lập, khi lượng người dùng tăng đột biến trong các sự kiện dã ngoại đô thị, ta chỉ cần mở rộng (scale) riêng dịch vụ `service_ai_vision` lên 3-5 pods mà không cần tốn tài nguyên nhân bản các dịch vụ khác.
     - Cơ sở dữ liệu PostgreSQL kèm bộ đệm kết nối **PgBouncer** cho phép duy trì hơn **`10,000 kết nối người dùng hoạt động đồng thời`**.

---

## 10. Hướng dẫn Triển khai Production (Production Deployment Guide)

Để đưa toàn bộ hệ thống lên môi trường đám mây (AWS, DigitalOcean, Google Cloud, hoặc VPS Ubuntu Linux), hãy thực hiện theo quy trình chuẩn sau:

```mermaid
flowchart LR
    subgraph CloudInfra["CƠ SỞ HẠ TẦNG CLOUD"]
        NginxProxy["🌐 Nginx Reverse Proxy\n(Cổng 80/443 SSL Let's Encrypt)"]
        DockerGateway["⚡ Docker: API Gateway (:8000)"]
        DockerBackend["📦 Docker Containers: 5 Microservices\n(:8010, :8012, :8013, :8014, :8015)"]
        ManagedDB[("🐘 PostgreSQL 16 + PostGIS")]
        StaticCDN["☁️ Vercel / Cloudflare CDN\n(Admin Web & Expo Web)"]
    end

    InternetUsers(("Khách hàng Internet")) --> NginxProxy
    NginxProxy --> DockerGateway
    DockerGateway --> DockerBackend
    DockerBackend --> ManagedDB
    InternetUsers --> StaticCDN
```

### Bước 1: Chuẩn bị Cơ sở Dữ liệu PostgreSQL + PostGIS

Khởi chạy dịch vụ PostgreSQL trên máy chủ sản xuất hoặc sử dụng dịch vụ Managed Database:

```bash
# Cài đặt extension PostGIS
sudo apt-get install -y postgresql-16 postgresql-16-postgis-3

# Tạo database và nạp toàn bộ cấu trúc 5 schema & dữ liệu 249 loài từ file backup duy nhất:
psql -U postgres -c "CREATE DATABASE wildnote;"
psql -U postgres -d wildnote -c "CREATE EXTENSION IF NOT EXISTS postgis;"
psql -U postgres -d wildnote -f wildnote_database.sql
```

### Bước 2: Đóng gói và Khởi chạy Microservices bằng Docker Compose

Tạo tệp `docker-compose.prod.yml` tại máy chủ Linux:

```yaml
version: "3.8"

services:
  gateway:
    build: ./backend_services/gateway
    ports:
      - "8000:8000"
    environment:
      - AUTH_URL=http://auth:8010
      - AI_VISION_URL=http://ai:8012
      - BIODIVERSITY_URL=http://bio:8013
      - COMMUNITY_URL=http://community:8014
      - CHATBOT_URL=http://chatbot:8015
    restart: always

  auth:
    build: ./backend_services/service_auth
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wildnote
      - JWT_SECRET_KEY=YourProductionSuperSecretKeyHere
    restart: always

  ai:
    build: ./backend_services/service_ai_vision
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wildnote
      - OPENROUTER_API_KEY=sk-or-v1-...
    volumes:
      - ./uploads/scans:/app/uploads
    restart: always

  bio:
    build: ./backend_services/service_biodiversity
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wildnote
    volumes:
      - ./uploads/species:/app/uploads
    restart: always

  community:
    build: ./backend_services/service_community
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wildnote
    volumes:
      - ./uploads/posts:/app/uploads
    restart: always

  chatbot:
    build: ./backend_services/service_chatbot
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wildnote
      - OPENROUTER_API_KEY=sk-or-v1-...
    restart: always
```

Chạy lệnh khởi động: `docker compose -f docker-compose.prod.yml up -d`

### Bước 3: Cấu hình Nginx Reverse Proxy & Chứng chỉ SSL Let's Encrypt

Tạo file cấu hình `/etc/nginx/sites-available/wildnote.conf`:

```nginx
server {
    server_name api.wildnote.yourdomain.com;

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Kích hoạt SSL tự động bằng Certbot:

```bash
sudo certbot --nginx -d api.wildnote.yourdomain.com
```

### Bước 4: Triển khai Ứng dụng Frontend

1. **Desktop Web Admin (`admin/`)**:
   - Chạy lệnh build: `cd admin && npm install && npm run build`
   - Đẩy thư mục `dist/` lên Vercel, Netlify hoặc phục vụ qua Nginx.
2. **Mobile App Client (`frontend_app/`)**:
   - Sử dụng dịch vụ **Expo Application Services (EAS Build)** để đóng gói ứng dụng:

     ```bash
     cd frontend_app
     npm install -g eas-cli
     eas login
     eas build:configure

     # Đóng gói file cài đặt APK / Android App Bundle (AAB) cho Google Play Store:
     eas build --platform android --profile production

     # Đóng gói file IPA cho Apple App Store:
     eas build --platform ios --profile production
     ```

---

## 11. Đăng nhập Google và Facebook

SSO được triển khai cho **ứng dụng người dùng `frontend_app` trên web và mobile**.
Trang Admin vẫn dùng luồng đăng nhập riêng. Cần cấu hình ứng dụng trên Google/Meta
và chạy migration database trước khi dùng với tài khoản thật.

### 11.1. Luồng và các file liên quan

1. Nút Google/Facebook mở trình duyệt hệ thống qua `expo-auth-session`.
2. Gateway chuyển `/auth/oauth/{provider}/authorize` tới Auth Service.
3. Auth Service tạo phiên xác thực 10 phút, cookie `HttpOnly` / `SameSite=Lax`,
   `state` ngẫu nhiên; Google còn có `nonce` và PKCE.
4. Google/Meta gửi authorization code về callback của **Gateway**. Backend đổi code
   bằng Client Secret và xác minh danh tính. Google kiểm tra chữ ký JWT, issuer,
   audience, expiry, nonce và email; Facebook kiểm tra app ID, subject và hạn token.
5. Backend tìm liên kết theo `(provider, provider_subject)` trong `auth.oauth_accounts`.
   Người dùng mới được tạo trong `auth.users` với role `customer`. Nếu email đã thuộc
   tài khoản khác, trả `SSO_ACCOUNT_EXISTS`; người dùng cần dùng cách đăng nhập ban đầu.
   **Chưa có giao diện liên kết thêm nhà cung cấp vào tài khoản đã tồn tại.**
6. Callback về ứng dụng chỉ chứa mã Wildnote dùng một lần, hạn 60 giây. Ứng dụng
   gửi mã + PKCE verifier đến `/auth/oauth/exchange` để nhận `{user, tokens}` và
   dùng lại store, SecureStore/local storage và refresh-token rotation hiện có.

| File | Nhiệm vụ |
|---|---|
| `backend_services/service_auth/app/core/oauth.py` | Gọi Google/Meta, xác minh danh tính |
| `backend_services/service_auth/app/routes/oauth.py` | Authorize, callback, đổi mã đăng nhập |
| `backend_services/service_auth/app/models_auth.py` | Model liên kết tài khoản và phiên SSO tạm |
| `frontend_app/src/hooks/useSocialSignIn.ts` | Mở trình duyệt, PKCE, nhận phiên Wildnote |
| `frontend_app/src/components/common/SocialAuthButtons.tsx` | Nút Google/Facebook, loading và lỗi |
| `wildnote_database/migrations/001_oauth_login.sql` | Bổ sung bảng phiên SSO, giữ nguyên dữ liệu cũ |

Không lưu access token Google/Facebook vào database hoặc đưa Client Secret xuống frontend.
Khi nhà cung cấp không trả email, ứng dụng yêu cầu cho phép truy cập email hoặc đăng ký bằng email.

### 11.2. Database và backend

Trong pgAdmin, mở Query Tool của database `wildnote`, chạy
`wildnote_database/migrations/000_auth_id_compatibility.sql`, sau đó
`wildnote_database/migrations/001_oauth_login.sql` bằng tài khoản chủ database.
Migration 000 hỗ trợ database cũ có ID kiểu UUID: chuyển các ID Auth sang
`varchar(36)` để khớp code hiện tại, giữ giá trị ID và các khóa ngoại; bổ sung
`users.user_uuid` cho bảng xếp hạng. Database đã dùng ID dạng chuỗi không cần
chuyển đổi lại. Sao lưu database trước khi nâng cấp.
File có thể chạy lại, không xóa tài khoản cũ. Nếu service dùng role khác
`wildnote_dev`, điều chỉnh dòng `GRANT` cuối file cho đúng role đó.
Database mới cần import `wildnote_database/wildnote_database.sql` trước migration.
SQLite local/test tự tạo bảng; PostgreSQL không tự đổi schema khi service khởi động.

Máy phát triển hiện dùng container `wildnote-postgres`, database `wildnote`,
địa chỉ `127.0.0.1:5433` trên Windows (cổng trong container là `5432`).
Cần mở Docker Desktop trước khi chạy backend. Thông tin đăng nhập nằm trong
`.env` backend và không đưa lên Git.

Tạo `backend_services/service_auth/.env` từ `.env.example`, điền kết nối database,
JWT và các giá trị SSO. Các giá trị sau minh họa cho web chạy trên cùng máy:

```dotenv
OAUTH_PUBLIC_URL=http://localhost:8000
OAUTH_REDIRECT_URIS=http://localhost:8081/oauth/callback,wildnote://oauth/callback
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
FACEBOOK_APP_ID=
FACEBOOK_APP_SECRET=
FACEBOOK_GRAPH_VERSION=
```

Điền `FACEBOOK_GRAPH_VERSION` bằng phiên bản Graph API đang được ứng dụng Meta hỗ trợ
(ví dụ định dạng `vXX.0`, không dùng nguyên chuỗi ví dụ). Để trống credentials của
nhà cung cấp nào thì nút tương ứng tắt. Khởi động lại Auth Service sau khi sửa `.env`.
Các secrets chỉ nằm trong `.env` backend đã được Git bỏ qua.

### 11.3. Tạo ứng dụng trên Google và Meta

**Google:** mở [Google Cloud Console](https://console.cloud.google.com/), chọn/tạo
project, cấu hình Google Auth Platform (branding, audience và test users khi ở chế
độ thử nghiệm). Tạo OAuth client loại **Web application** vì backend nhận callback.
Thêm Authorized redirect URI đúng tuyệt đối — URI local cho dev web và URI tunnel
cố định cho điện thoại:

```text
http://localhost:8000/auth/oauth/google/callback
https://unexcessive-previsible-susie.ngrok-free.dev/auth/oauth/google/callback
```

Copy Client ID và Client Secret vào hai biến `GOOGLE_*` trên backend. Luồng hiện tại
đi qua trình duyệt hệ thống và backend, nên dùng web client cho cả web/mobile.
Xem [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect).

**Facebook:** mở [Meta for Developers](https://developers.facebook.com/apps/),
tạo/chọn app có Facebook Login; cấu hình đăng nhập web và **Valid OAuth Redirect URIs**.
Điền URL công khai của Gateway, ví dụ:

```text
https://api.your-domain.com/auth/oauth/facebook/callback
```

Copy App ID, App Secret và phiên bản Graph API từ dashboard vào `FACEBOOK_*`.
Dùng tài khoản có quyền thử nghiệm trong app khi app chưa được mở cho người dùng
thực tế; hoàn tất các yêu cầu hiển thị trong dashboard trước khi phát hành.
Xem [Facebook Login](https://developers.facebook.com/docs/facebook-login/).

Khi thử Facebook hoặc điện thoại thật, dùng Gateway HTTPS có địa chỉ ổn định.
Chiến lược hiện tại là **ngrok static domain**
(`https://unexcessive-previsible-susie.ngrok-free.dev`) — hostname giữ nguyên qua
mỗi lần restart, nên chỉ cần đăng ký callback ở nhà cung cấp một lần. Nếu đổi
domain (hoặc quay lại quick tunnel ngẫu nhiên), phải cập nhật đồng bộ
`OAUTH_PUBLIC_URL` (backend `.env`), `EXPO_PUBLIC_API_URL`
(`frontend_app/.env`) và callback đã đăng ký ở Google/Meta. Không dùng cổng nội
bộ `8010` làm callback công khai.

### 11.4. Chạy frontend

Trong `frontend_app/.env`, đặt `EXPO_PUBLIC_USE_MOCK=0` và
`EXPO_PUBLIC_API_URL=http://localhost:8000` khi thử web cùng máy, hoặc URL HTTPS
Gateway khi dùng điện thoại. Không đặt Google/Meta secrets trong biến `EXPO_PUBLIC_*`.

```powershell
cd frontend_app
npm ci
npm run web
```

Web callback là `http://localhost:8081/oauth/callback`. Nếu thay domain/cổng frontend,
thêm chính xác URL callback mới vào `OAUTH_REDIRECT_URIS`; không dùng wildcard.
Web production cần HTTPS và cấu hình hosting trả `index.html` cho đường dẫn
`/oauth/callback` (SPA fallback). Cho phép popup trên trình duyệt.

Mobile đã khai báo scheme `wildnote`; callback là `wildnote://oauth/callback`.
Cần **development build hoặc bản cài native**, rồi build lại sau khi đổi scheme/plugin.
Expo Go không hỗ trợ đầy đủ luồng OAuth này. Trên Windows có thể build Android bằng
`npx expo run:android` khi đã cài Android SDK; iOS cần macOS hoặc EAS Build.
Nếu không cài Android SDK, đăng nhập tài khoản Expo rồi tạo Android APK trên EAS:

```powershell
cd frontend_app
npx eas-cli login
npx eas-cli build --platform android --profile development
npx expo start --dev-client --tunnel
```

Lệnh trên tạo APK cho Android. Với iPhone, cần tài khoản Apple Developer có
quyền ký ứng dụng và đăng ký iPhone bằng `npx eas-cli device:create`, sau đó
chạy `npx eas-cli build --platform ios --profile development`. Cài bản build
trên iPhone trước khi quét QR của Metro. Nếu có máy Mac và iPhone kết nối trực
tiếp, có thể dùng `npx expo run:ios --device` thay cho EAS.
`npm start` vẫn mở Expo Go để xem giao diện nhưng SSO native sẽ bị vô hiệu;
`npm run start:dev -- --tunnel` mở dự án bằng development build để thử SSO.
Backend và điện thoại phải truy cập cùng một Gateway HTTPS ổn định; cấu hình
`OAUTH_PUBLIC_URL` trên backend và `EXPO_PUBLIC_API_URL` trong `frontend_app/.env`
trỏ đến Gateway đó, đồng thời đăng ký callback Google/Meta theo URL HTTPS mới.
Tài khoản Expo chỉ cần cho bước build, không đặt mật khẩu Expo hay OAuth secret
vào mã nguồn.
Xem [hướng dẫn OAuth của Expo](https://docs.expo.dev/guides/authentication/).

### 11.5. Kiểm tra và API

| Method | Gateway endpoint | Mục đích |
|---|---|---|
| GET | `/auth/oauth/providers` | Trả `{google: boolean, facebook: boolean}`; không trả secrets |
| GET | `/auth/oauth/{provider}/authorize` | Bắt đầu đăng nhập; nhận `redirect_uri`, `state`, `code_challenge`, `code_challenge_method=S256`, `response_type=code` |
| GET | `/auth/oauth/{provider}/callback` | Google/Facebook gọi; kiểm tra state và cookie cùng trình duyệt |
| POST | `/auth/oauth/exchange` | JSON `{code, codeVerifier, redirectUri}`; trả `{user, tokens}` |

`provider` là `google` hoặc `facebook`. Backend dọn phiên SSO hết hạn mỗi giờ.
Sau khi điền credentials và cấu hình callback, kiểm tra đăng nhập thật trên
Google/Meta để xác nhận luồng hoạt động.

---

## 12. Hướng dẫn Chạy Tunnel Công Khai (4G/Internet) & Các File Cần Thay Đổi

Khi kiểm thử ngoài thực địa (dùng mạng 4G/5G trên điện thoại), kiểm thử từ xa qua Internet, hoặc khi mạng Wi-Fi trường học/công ty chặn kết nối LAN giữa điện thoại và máy tính, hệ thống hỗ trợ kết nối qua tunnel công khai.

### 12.1. Ngrok static domain (đang dùng — hostname cố định)

Google/Facebook chỉ chấp nhận đúng `redirect_uri` đã đăng ký trong console, nên
**SSO mobile cần hostname không đổi giữa các lần restart**. Dự án đang dùng ngrok
free static domain: `https://unexcessive-previsible-susie.ngrok-free.dev`.

Mở terminal riêng và chạy:

```powershell
# Lần đầu trên máy mới: lấy authtoken từ https://dashboard.ngrok.com/get-started/your-authtoken
ngrok config add-authtoken <NGROK_AUTHTOKEN>

# Mỗi lần cần mở tunnel (hoặc dùng script kèm sẵn):
ngrok http 8000 --domain=unexcessive-previsible-susie.ngrok-free.dev
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start-tunnel.ps1
```

Domain giữ nguyên qua mỗi lần restart → callback đã đăng ký ở Google/Meta vẫn
đúng, không phải vào console đổi gì cả.

> ⚠️ Lần đầu mở `https://...ngrok-free.dev` bằng trình duyệt sẽ thấy trang cảnh
> báo của ngrok — bấm **Visit Site** một lần cho mỗi phiên (cookie được lưu lại).
> Lệnh `fetch`/`axios` từ app **không** bị ảnh hưởng; chỉ điều hướng trình duyệt
> (như callback của Google) mới thấy trang này.

Cloudflare Quick Tunnel (`cloudflared tunnel --url http://localhost:8000`) vẫn
dùng được cho test thường, nhưng hostname đổi mỗi lần khởi động → với SSO phải
vào Google/Facebook Console đổi lại URI **mỗi lần**. Chỉ dùng quick tunnel khi
không cần đăng nhập Google/Facebook.

### 12.2. Danh Sách Các File Cần Thay Đổi Khi Đổi Địa Chỉ Tunnel

Với static domain thì chỉ cần cấu hình một lần. Khi đổi sang domain khác, cập
thế các file sau cho cùng một địa chỉ:

#### 1. File 1: `frontend_app/.env` (Bắt buộc cho Mobile App & Web Client)

Mở tệp `frontend_app/.env` và cập nhật biến `EXPO_PUBLIC_API_URL` trỏ vào URL tunnel:

```env
EXPO_PUBLIC_USE_MOCK=0

EXPO_PUBLIC_API_URL=https://unexcessive-previsible-susie.ngrok-free.dev
```

> ⚠️ **LƯU Ý SỐNG CÒN (CRITICAL)**:  
> Expo Metro Bundler chỉ nạp các biến môi trường `EXPO_PUBLIC_*` vào bundle mã nguồn **duy nhất một lần khi khởi động**. Mỗi khi sửa đổi tệp `frontend_app/.env`, bạn **BẮT BUỘC PHẢI KHỞI ĐỘNG LẠI EXPO VỚI CỜ XÓA CACHE (`-c`)**:
>
> ```powershell
> cd frontend_app
> npx expo start -c
> ```
>
> _(Nếu không có cờ `-c`, ứng dụng trên điện thoại sẽ tiếp tục gọi về IP cũ và báo lỗi Network Error)._

#### 2. File 2: `admin/.env` (Nếu Quản trị viên truy cập Web Admin từ xa qua Internet)

Nếu bạn mở giao diện Web Admin từ một máy tính khác qua Internet, tạo hoặc sửa tệp `admin/.env` (sao chép từ `admin/.env.example`):

```env
# Trỏ Web Admin về API Gateway qua tunnel:
VITE_API_URL=https://unexcessive-previsible-susie.ngrok-free.dev
```

Sau đó khởi động lại Web Admin:

```powershell
cd admin
npm run dev
```

#### 3. File 3: `backend_services/service_auth/.env` (Bắt buộc cho SSO Google/Facebook)

Biến `OAUTH_PUBLIC_URL` quyết định `redirect_uri` mà backend gửi lên Google/Meta.
Phải trùng khớp tuyệt đối với URI đã đăng ký trong Google Cloud Console / Meta
Dashboard:

```env
OAUTH_PUBLIC_URL=https://unexcessive-previsible-susie.ngrok-free.dev
```

Khởi động lại **Auth Service** (port 8010) sau khi sửa — env chỉ được đọc lúc
service start. Nếu `OAUTH_PUBLIC_URL` không khớp với domain đang mở trên
ngrok/cloudflared, lỗi SSO là `400: redirect_uri_mismatch`.

#### 4. Chạy Expo Metro Bundler ở Chế độ Tunnel (Khi Quét mã QR từ 4G)

Nếu điện thoại di động dùng 4G khác mạng Wi-Fi với máy tính, ứng dụng **Expo Go** trên điện thoại sẽ không tải được mã nguồn JS qua địa chỉ IP nội bộ `192.168.x.x`. Hãy bật chế độ Tunnel cho cả Expo:

```powershell
cd frontend_app
npx expo start --tunnel -c
```

_(Điện thoại quét mã QR sẽ tải gói bundle mã nguồn thông qua máy chủ trung gian của Expo và sau đó gửi API về Cloudflare Tunnel một cách mượt mà)._

---

## 13. Lệnh Terminal Khởi Chạy Nhanh Cho Developer (Quickstart Commands)

Dành cho lập trình viên mới clone dự án về máy. Mở **Terminal (PowerShell)** tại thư mục gốc repository.

> **Máy dev có file local `start-all.bat` / `stop-all.bat`** (công cụ cá nhân, không nằm trong repo): chỉ cần chạy `start-all.bat` để khởi động toàn bộ hệ thống theo đúng trình tự bên dưới — PostgreSQL → 6 backend → Admin `:5173` → Expo `:8081` (`--tunnel`) → ngrok gateway. Script tự bỏ qua cổng đã đang chạy (chạy lại nhiều lần được), tự kiểm tra sức khỏe và tự mở trình duyệt. Dừng tất cả bằng `stop-all.bat`. Thêm `--noopen` (không tự mở trình duyệt) hoặc `--nopause` (không pause cuối cửa sổ) nếu cần. Không có file thì làm theo các bước tay:

```powershell
# 1. CÀI ĐẶT PACKAGE CHO TOÀN BỘ HỆ THỐNG
# Cài đặt Frontend Admin và Client:
npm --prefix admin install; npm --prefix frontend_app install
# Cài đặt Python Dependencies cho cả 6 dịch vụ Backend:
backend_services\service_auth\.venv\Scripts\python.exe -m pip install -r backend_services\service_auth\requirements.txt -r backend_services\service_ai_vision\requirements.txt -r backend_services\service_biodiversity\requirements.txt -r backend_services\service_community\requirements.txt -r backend_services\service_chatbot\requirements.txt -r backend_services\gateway\requirements.txt

# 2. KHỞI CHẠY DATABASE (PostgreSQL + PostGIS) VÀ PGADMIN
# Bật dịch vụ PostgreSQL & pgAdmin 4 trên máy local (hoặc qua Windows Services: Start -> pgAdmin 4 / postgresql-x64)
# Mở pgAdmin 4 tạo database 'wildnote' (kèm extension postgis), sau đó nạp file dữ liệu mẫu:
psql -U postgres -d wildnote -f wildnote_database.sql

# 3. KHỞI CHẠY TOÀN BỘ 6 DỊCH VỤ BACKEND (CHỈ BẰNG 1 DÒNG LỆNH DUY NHẤT)
Start-Process powershell "-NoExit","-Command","cd backend_services/service_auth; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010"; Start-Process powershell "-NoExit","-Command","cd backend_services/service_ai_vision; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8012"; Start-Process powershell "-NoExit","-Command","cd backend_services/service_biodiversity; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8013"; Start-Process powershell "-NoExit","-Command","cd backend_services/service_community; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8014"; Start-Process powershell "-NoExit","-Command","cd backend_services/service_chatbot; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8015"; Start-Process powershell "-NoExit","-Command","cd backend_services/gateway; .\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000"

# 4. (TÙY CHỌN CHO 4G/INTERNET) KHỞI CHẠY TUNNEL CÔNG KHAI (NGROK STATIC DOMAIN)
Start-Process powershell "-NoExit","-Command","ngrok http 8000 --domain=unexcessive-previsible-susie.ngrok-free.dev"
# hoặc dùng script kèm sẵn (khuyến nghị):
# powershell -ExecutionPolicy Bypass -File scripts\start-tunnel.ps1

# 5. KHỞI CHẠY DESKTOP WEB ADMIN (Cổng :5173) VÀ CLIENT APP (Web :8081 & Mobile Expo)
Start-Process powershell "-NoExit","-Command","cd admin; npm run dev"; Start-Process powershell "-NoExit","-Command","cd frontend_app; npx expo start -c --tunnel"
# - Web máy tính: http://localhost:8081  (SSO Google/Facebook dùng redirect_uri của localhost:8081)
# - Điện thoại: quét QR trong cửa sổ Expo — URL tunnel https://...on.expo.app, chạy được cả qua 4G.
#   QR mặc định trỏ development build; nếu dùng Expo Go thì bấm phím `s` để chuyển sang QR cho Expo Go.

# 6. KIỂM TRA TRẠNG THÁI HỆ THỐNG
curl -s http://localhost:8000/health        # Gateway tổng (6 service)
curl -s https://unexcessive-previsible-susie.ngrok-free.dev/health   # Gateway qua tunnel công khai
# Web Admin : http://localhost:5173
# Web App   : http://localhost:8081

# 7. DỪNG HỆ THỐNG: Ctrl+C từng cửa sổ, hoặc chạy stop-all.bat nếu có
#    (stop-all kill các cửa sổ wn-* và mọi process ngrok).
```

---

## 14. Ghi chú các file thay đổi — Google/Facebook SSO và database

Cập nhật ngày **05/11/2026**. Phạm vi: các thay đổi đang có trong working tree so với commit hiện tại, thuộc đợt tích hợp SSO, chuẩn bị database và chạy local. Đây không phải danh sách toàn bộ thay đổi trong lịch sử dự án. Các đường dẫn bên dưới tính từ thư mục gốc repository.

**Trạng thái thực tế:** người dùng đã xác nhận đăng nhập Google bằng tài khoản Gmail thành công trên web local. Facebook đã được cấu hình riêng trên máy với Graph API `v27.0`; đã kiểm tra backend chuyển hướng tới Facebook đúng callback, chưa xác nhận đăng nhập Facebook thật hoàn tất. Luồng mobile đã được chuẩn bị trong code, chưa xác nhận đăng nhập trên thiết bị thật. Cấu trúc thư mục cũ được giữ nguyên.

### 14.1. Backend đăng nhập — `backend_services/service_auth/`

| File | Thay đổi | Chức năng / lý do |
|---|---|---|
| `backend_services/service_auth/app/core/oauth.py` | Thêm mới | Giao tiếp với Google/Facebook: tạo URL đăng nhập, đổi mã từ nhà cung cấp và xác minh danh tính. Kiểm tra Google ID token và Facebook token trước khi chấp nhận người dùng. |
| `backend_services/service_auth/app/routes/oauth.py` | Thêm mới | Cung cấp 4 API SSO: danh sách provider, bắt đầu đăng nhập, callback và đổi mã lấy phiên Wildnote. Kiểm tra state, cookie, callback được cho phép và PKCE; mã đăng nhập chỉ dùng một lần. |
| `backend_services/service_auth/app/config.py` | Sửa | Đọc cấu hình Google/Meta, URL Gateway công khai và danh sách callback frontend được cho phép từ biến môi trường. |
| `backend_services/service_auth/app/models_auth.py` | Sửa | Thêm model `OAuthAccount` cho liên kết tài khoản với provider và `OAuthLogin` cho trạng thái đăng nhập tạm thời. |
| `backend_services/service_auth/app/main.py` | Sửa | Đăng ký router OAuth vào FastAPI và bổ sung dọn các phiên OAuth hết hạn. |
| `backend_services/service_auth/requirements.txt` | Sửa | Chuyển `httpx` từ nhóm ghi chú dành cho test sang dependency dùng khi chạy OAuth; giữ phiên bản `0.27.0`. |
| `backend_services/service_auth/.env.example` | Sửa | Bổ sung tên biến và cấu hình mẫu cho OAuth để người khác biết cần thiết lập gì; không chứa credentials thật. |
| `backend_services/service_auth/tests/test_oauth.py` | Thêm mới | Kiểm thử đăng nhập, xác minh provider, callback, PKCE, hết hạn, chống dùng lại mã, email trùng và tài khoản bị khóa. |
| `backend_services/service_auth/README.md` | Sửa | Bổ sung mô tả SSO, API liên quan, thứ tự migration và liên kết đến hướng dẫn cấu hình. |

Tài khoản SSO mới nhận vai trò customer. Code không tự động ghép vào tài khoản cũ chỉ vì trùng email; đăng nhập quản trị vẫn dùng luồng hiện có.

### 14.2. Ứng dụng người dùng — `frontend_app/`

| File | Thay đổi | Chức năng / lý do |
|---|---|---|
| `frontend_app/src/hooks/useSocialSignIn.ts` | Thêm mới | Điều phối đăng nhập Google/Facebook: tạo state và PKCE, mở cửa sổ đăng nhập, nhận callback, đổi mã và lưu phiên qua luồng auth hiện có. |
| `frontend_app/src/components/common/SocialAuthButtons.tsx` | Sửa | Nối nút Google/Facebook với SSO thật, kiểm tra provider khả dụng và hiển thị trạng thái xử lý/lỗi. |
| `frontend_app/src/features/authen/SignIn.tsx` | Sửa | Kết nối các nút đăng nhập mạng xã hội với màn hình đăng nhập. |
| `frontend_app/src/features/authen/SignUp.tsx` | Sửa | Kết nối các nút mạng xã hội với màn hình đăng ký. |
| `frontend_app/src/types/auth.ts` | Sửa | Bổ sung thông báo cho các mã lỗi SSO do backend trả về. |
| `frontend_app/index.ts` | Sửa | Hoàn tất callback trong popup web; khi popup hoàn tất thì không khởi tạo lại toàn bộ ứng dụng trong cửa sổ đó. |
| `frontend_app/app.json` | Sửa | Khai báo scheme `wildnote` cho callback mobile và plugin `expo-web-browser`. |
| `frontend_app/package.json` | Sửa | Thêm `expo-auth-session`, `expo-web-browser`, `expo-crypto` phục vụ luồng OAuth. |
| `frontend_app/package-lock.json` | Sửa tự động | Ghi lại phiên bản và cây dependency sau khi thêm thư viện; cần giữ để cài đặt nhất quán bằng `npm ci`. |

### 14.3. Database và tài liệu chung

| File | Thay đổi | Chức năng / lý do |
|---|---|---|
| `wildnote_database/migrations/000_auth_id_compatibility.sql` | Thêm mới | Chuyển kiểu ID của users/roles và các khóa ngoại liên quan trong schema auth từ UUID sang chuỗi 36 ký tự để khớp code Auth hiện tại, giữ giá trị ID và dữ liệu. Bổ sung `user_uuid`, đồng bộ bằng trigger và điều chỉnh view bảng xếp hạng. |
| `wildnote_database/migrations/001_oauth_login.sql` | Thêm mới | Bảo đảm có bảng `auth.oauth_accounts`, thêm `auth.oauth_login_attempts`, index và quyền truy cập cho service. Chạy sau migration `000`. |
| `README.md` | Sửa | Cập nhật mục 11 về SSO thật, cấu hình Google/Meta, migration, callback web/mobile và kiểm thử; bổ sung mục 14 này để ghi lại từng file đã thay đổi. |

Hai migration đã được thử trên database khôi phục từ backup rồi áp dụng vào PostgreSQL local. Khi áp dụng đã kiểm tra dữ liệu của 38 bảng có sẵn được giữ nguyên, ngoại trừ phần cột mới được bổ sung theo migration. Việc này xác nhận phần chuẩn bị database cho SSO, không có nghĩa mọi tính năng của toàn bộ hệ thống đã được kiểm thử đầy đủ.

### 14.4. Cấu hình và file sinh ra riêng trên máy

- `backend_services/service_auth/.env`: tạo/cập nhật kết nối PostgreSQL local, JWT secret, cấu hình OAuth, credentials Google lấy từ JSON đã tải và cấu hình Facebook do người dùng cung cấp. Bổ sung các biến `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` để các service đọc chung theo cơ chế có sẵn. File được Git bỏ qua; không đưa nội dung bí mật vào README hoặc commit.
- File JSON OAuth do người dùng tải nằm ngoài repository, trong Downloads; chỉ đọc để nhập cấu hình vào `.env`, không thêm JSON này vào source code.
- Các thư mục `.venv/` của service, `node_modules/` của frontend/Admin và cache do công cụ tạo là môi trường chạy local, không thuộc 21 file mã nguồn/tài liệu liệt kê ở trên và không cần commit.
- Log chạy dịch vụ nằm ngoài repository tại `%LOCALAPPDATA%/Wildnote/logs/`. Backup trước migration và bản ghi đối chiếu nằm tại `%LOCALAPPDATA%/Wildnote/backups/`, gồm `wildnote-before-sso-20261104-191209.dump` và `sso-migration-state.json`. Không đưa backup dữ liệu người dùng vào Git.

### 14.5. Kiểm tra đã thực hiện

- Bộ test riêng SSO: **35 test pass** trong lần kiểm tra trước khi chạy ứng dụng; frontend đã qua typecheck và build web. Đây không phải khẳng định toàn bộ test của repository đều pass.
- Trước khi commit ngày 05/11/2026, chạy lại bộ test OAuth và logout trên database test riêng: **40 test pass**, 29 test khác không được chọn trong lần chạy này.
- Khi khởi động local ngày 05/11/2026: PostgreSQL hoạt động; Gateway báo đủ 5 backend service đang chạy; trang người dùng và Admin tải được; các API danh sách loài, sự kiện, bảng xếp hạng và catalog trả HTTP 200.
- Người dùng xác nhận đăng nhập Google thật thành công trên web local ngày 05/11/2026.
- Chưa xác nhận đăng nhập Facebook/mobile; chatbot còn thiếu khóa API để gọi mô hình. Các kiểm tra khởi động không thay thế kiểm thử toàn bộ chức năng.

### 14.6. Sửa thông báo đăng xuất trên web — 05/11/2026

- File sửa thêm: `frontend_app/src/features/profile_settings/Settings.tsx`.
- Quy tắc backend có sẵn `AUTH_SIGNOUT_COOLDOWN_DAYS` mặc định là 7, chặn tài khoản mới đăng xuất trên web. Trước đây giao diện gọi `Alert.alert`, nhưng hàm này không hiển thị thông báo trong bản React Native Web đang cài, khiến người dùng không thấy lý do bị chặn.
- Hiển thị lỗi ngay dưới nút đăng xuất trên cả web/mobile; thêm trạng thái `Signing out…`, khóa nút khi đang xử lý và đổi nhãn `Sign out (dev)` thành `Sign out`.
- Bản sửa giao diện không thay đổi quy tắc cooldown hay việc thu hồi refresh token. Có thể cấu hình `AUTH_SIGNOUT_COOLDOWN_DAYS=0` trong `.env` của Auth để tắt cooldown, rồi khởi động lại Auth Service.
- Kiểm tra: `npm run typecheck` thành công.
- Theo yêu cầu người dùng, đã đặt `AUTH_SIGNOUT_COOLDOWN_DAYS=0` trong `backend_services/service_auth/.env` riêng trên máy và khởi động lại Auth Service. Giá trị mặc định trong source code vẫn được giữ nguyên.
- Đã kiểm tra bằng database SQLite tạm, tách khỏi dữ liệu thật: tài khoản mới đăng xuất trên web trả HTTP 200; refresh token vừa đăng xuất bị từ chối; gọi đăng xuất lại vẫn thành công. Auth Service local hoạt động và cả Google/Facebook đều đã có cấu hình; đăng nhập Facebook thật vẫn cần người dùng thử.

### 14.7. Admin đăng nhập bằng username — 06/11/2026

Super Admin tạo tài khoản tại **Users → Add New Account**, nhập username,
mật khẩu, tên hiển thị, email khôi phục và chọn **Science Moderator** hoặc
**Community Manager**. Sau đó giao username và mật khẩu cho người quản trị.
Đăng nhập Admin không yêu cầu nhập email hay OTP. Mỗi tài khoản vẫn có vai trò
và quyền trong database; chỉ Super Admin được tạo hai loại tài khoản này.

Khi quên mật khẩu, chọn **Forgot password?** trên trang Admin, nhập email khôi phục,
nhập OTP gửi đến email rồi đặt mật khẩu mới. Email phải là hộp thư thật và Auth
phải được cấu hình SMTP. Đổi mật khẩu thu hồi các refresh token đang hoạt động;
access token đã cấp vẫn theo thời hạn hết hạn hiện có. Luồng đăng nhập người dùng
thường và Google/Facebook không thay đổi.

**Database:** chạy lần lượt migration `000`, `001`, rồi
`wildnote_database/migrations/002_admin_usernames.sql` trước khi chạy Auth phiên bản
này. Migration `002` thêm username cho Admin và bảng audit; không đổi mật khẩu,
vai trò hoặc dữ liệu tài khoản cũ. Đã áp dụng trên máy local: hai username cũ là
`science` và `community`. Email `.test` của chúng không nhận được OTP thật.
Bản backup trước thay đổi nằm ngoài Git trong `%LOCALAPPDATA%/Wildnote/backups/`.

**Super Admin đầu tiên:** cấu hình `BOOTSTRAP_ADMIN_USERNAME`,
`BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` trong `.env` riêng của Auth,
dùng email chưa thuộc tài khoản khác, sau đó khởi động Auth. Xóa cấu hình mật khẩu
bootstrap sau khi tạo thành công. Xem thêm
[hướng dẫn Auth](backend_services/service_auth/README.md#admin-usernames-and-password-recovery).

Các file thay đổi cho chức năng này:

| File | Nội dung |
|---|---|
| `backend_services/service_auth/app/db/models_user.py` | Thêm username tùy chọn vào User |
| `backend_services/service_auth/app/models_auth.py` | Model audit cho thao tác tạo Admin trong cùng transaction |
| `backend_services/service_auth/app/routes/schemas.py` | Hợp đồng đăng nhập Admin bằng username và chuẩn hóa username |
| `backend_services/service_auth/app/routes/auth.py` | Tạo Admin, kiểm tra trùng username/email, đăng nhập không OTP, bootstrap username và chặn Super Admin tự bỏ quyền |
| `backend_services/service_auth/tests/test_admin_api.py` | Kiểm thử đăng nhập, phân quyền tạo tài khoản và khôi phục mật khẩu |
| `wildnote_database/migrations/002_admin_usernames.sql` | Migration bổ sung, có thể chạy lại |
| `admin/src/pages/Login.tsx` | Đăng nhập username và ba bước khôi phục mật khẩu |
| `admin/src/components/users/UserFormModal.tsx` | Nhập username và email khôi phục khi tạo Admin |
| `admin/src/components/users/UserDetailPanel.tsx` | Hiển thị username |
| `admin/src/api/drivers/types.ts`, `admin/src/api/drivers/liveDriver.ts` | Kết nối API đăng nhập, tạo tài khoản và khôi phục mật khẩu |
| `admin/src/store/authStore.ts`, `admin/src/types.ts` | Kiểu dữ liệu và trạng thái đăng nhập theo username |
| `postman/Wildnote Local API.postman_collection.json` | Cập nhật request đăng nhập và tạo Admin |
| `backend_services/service_auth/README.md`, `README.md` | Hướng dẫn sử dụng, migration và kiểm thử |

Kiểm tra: build Admin thành công; **11 kiểm thử Admin trên PostgreSQL tạm đều
pass**, migration chạy lại hai lần thành công. Bộ test Auth trên SQLite có **77
pass, 3 fail**; ba lỗi đã tồn tại trước thay đổi này (bảng permission PostgreSQL
không có trong SQLite và hai kiểm thử avatar liên quan Pillow). Chưa xác nhận
gửi OTP đến Gmail thật vì máy chưa cấu hình SMTP; chưa có Super Admin local trước
đợt thay đổi này.

### 14.8. Sửa lỗi Dashboard thiếu bảng database — 06/11/2026

- Triệu chứng: Super Admin đăng nhập thành công nhưng System Overview hiện
  `Something went wrong. Please try again.`. API `GET /admin/dashboard` trả 500
  vì PostgreSQL local chưa có `biodiversity.species_proposals`.
- Đối chiếu schema local với `wildnote_database/wildnote_database.sql` phát hiện
  còn thiếu `community.content_reports`, `community.support_tickets` và
  `community.support_ticket_messages`.
- Thêm `wildnote_database/migrations/003_admin_workflow_tables.sql`: bổ sung đúng
  bốn bảng đã định nghĩa trong SQL gốc, gồm khóa ngoại, kiểm tra trạng thái,
  index và quyền cho service. Chạy sau migration `002`. Không thay cấu trúc
  thư mục hoặc nhập đè toàn bộ database.
- Đã thử trên database PostgreSQL tạm: chạy migration hai lần, tạo dữ liệu mẫu,
  kiểm tra trạng thái không hợp lệ bị từ chối, khóa ngoại xóa dây chuyền và số
  lượng đề xuất chờ duyệt trên Dashboard. Database tạm đã được xóa sau kiểm tra.
- Đã backup database local trước khi áp dụng vào
  `%LOCALAPPDATA%/Wildnote/backups/wildnote-before-dashboard-fix-20261106-230045.dump`.
  Đối chiếu nội dung của 40 bảng cũ trước/sau: giữ nguyên. Sau cập nhật,
  `GET /admin/dashboard` qua Gateway trả HTTP 200 với đủ bốn chỉ số và sáu tháng
  dữ liệu biểu đồ. Chỉ cần tải lại trang Admin; không cần đổi mật khẩu.
- Các file thay đổi trong lần sửa này: migration `003`, `README.md` và
  `backend_services/service_auth/README.md`.

### 14.9. Tăng cường bảo mật & độ ổn định xác thực (Auth Hardening)

Cập nhật đồng bộ trên 5 microservice backend, `admin/` và `frontend_app/`:

1. **Đồng bộ `session_version` trên cả 5 microservice**: `service_ai_vision`, `service_biodiversity`, `service_community` và `service_chatbot` kiểm tra `claims.get("ver", 0) == auth.users.session_version` (loại bỏ `bool`/non-`int`) tương tự `service_auth`, giúp thu hồi access JWT tức thì khi đổi mật khẩu, vô hiệu hóa tài khoản hoặc phát hiện replay.
2. **Khóa single-flight refresh & chặn retry public auth (`frontend_app`)**: gộp các lần gọi `refreshTokens()` đồng thời khi nhiều request cùng gặp `401` vào một promise `refreshInFlight` duy nhất, và bỏ qua interceptor refresh cho các endpoint auth public.
3. **Cooldown im lặng cho `POST /auth/forgot-password`**: không gửi lại email OTP reset trong thời gian `RESEND_COOLDOWN_SECONDS` (60 giây) nhưng vẫn trả HTTP `200` để chống spam SMTP mà không làm lộ thông tin tài khoản (đồng bộ cả `devDriver`).
4. **Thu hồi toàn bộ phiên khi phát hiện Refresh Token Reuse**: khi replay một refresh token đã bị xoay vòng (`replaced_by IS NOT NULL`), `service_auth` gọi `_invalidate_all_sessions` để vừa revoke mọi refresh token vừa tăng `session_version`.
5. **Phục vụ avatar qua HTTP URL ngắn & bảo vệ `SecureStore`**: ảnh đại diện vẫn nén JPEG 256×256 lưu trong PostgreSQL, nhưng `user_payload` và `/auth/me/avatar*` trả URL ngắn `/auth/users/{id}/avatar?v=<hash12>` được phục vụ qua `GET /auth/users/{id}/avatar`, bảo vệ `PATCH /auth/me` & `PATCH /admin/users/{id}` không ghi đè dữ liệu base64 trong DB bằng URL tự tham chiếu, và thêm guard kích thước khi ghi `SecureStore` trên mobile.
6. **Hoàn thiện logout & auto-refresh 401 cho Admin Console (`admin/`)**: `logout()` gọi `POST /auth/logout` để thu hồi refresh token phía server; bổ sung response interceptor tự refresh khi `401` kèm single-flight lock và silent refresh timer.
7. **Gỡ bỏ chặn đăng xuất 7 ngày trên Web**: đặt mặc định `AUTH_SIGNOUT_COOLDOWN_DAYS=0` và để `POST /auth/logout` luôn thu hồi refresh token ngay lập tức (cả backend lẫn `devDriver`).
