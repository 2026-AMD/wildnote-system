# Wildnote Authentication Service (service_auth)

FastAPI microservice implementing the auth contract used by
`frontend_app` (folder `src/features/authen` + `src/api/drivers`).
Runs against the shared PostgreSQL database (`auth` schema) defined in
`infrastructure/postgres`.

## Google / Facebook social sign-in

Customer web/mobile SSO is implemented in `app/routes/oauth.py` and
`app/core/oauth.py`. Run `../../wildnote_database/migrations/000_auth_id_compatibility.sql`
followed by `../../wildnote_database/migrations/001_oauth_login.sql`
as the database owner, then configure the provider credentials in `.env`.
The existing `auth.oauth_accounts` table stores provider identities; the added
`auth.oauth_login_attempts` table stores short-lived state and hashed login codes.
See [the project setup guide](../../README.md#11-đăng-nhập-google-và-facebook)
for Google/Meta setup, exact callback URLs, frontend configuration and tests.

Endpoints: `GET /auth/oauth/providers`,
`GET /auth/oauth/{google|facebook}/authorize`,
`GET /auth/oauth/{google|facebook}/callback`, `POST /auth/oauth/exchange`.
The final exchange requires PKCE and returns the existing `{user, tokens}` contract.
Existing email accounts are not automatically linked. Social sign-in is for customers;
admin accounts use the username/password flow below.

## Admin usernames and password recovery

Run `../../wildnote_database/migrations/002_admin_usernames.sql` after migrations
`000` and `001`, before starting this version of Auth. It adds a nullable unique
username for admin accounts and the admin audit table. Existing admins receive a
username derived from their email (Super Admin: `admin`, or a unique fallback if
that name is taken). Passwords, roles and customer accounts are preserved.

- Super Admin creates Science Moderator or Community Manager accounts using
  `POST /admin/users`: `{username, email, displayName, password, roleCode}`.
  `roleCode` is `science_moderator` or `community_manager`.
- `POST /admin/auth/login` accepts `{username, password}`. It does not send an OTP
  or require email verification. The account must be active and have an admin role.
- Usernames are normalized to lowercase, must be unique and contain 3–50
  characters: letters, digits, dots, underscores or hyphens; first character must
  be a letter or digit. Email is a unique recovery address; use a real inbox.
- Forgotten password: `/auth/forgot-password` → `/auth/verify-otp`
  with `purpose: "reset"` → `/auth/reset-password`. The Admin login page includes
  these three steps. Reset revokes active refresh tokens; already-issued access
  and immediately invalidates both refresh tokens and existing access tokens.
- Configure real SMTP delivery in `.env` for recovery emails. Login itself does
  not need SMTP. Addresses ending in `.test` cannot receive real recovery emails.
- To provision the first Super Admin, set `BOOTSTRAP_ADMIN_USERNAME`,
  `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` and optionally
  `BOOTSTRAP_ADMIN_NAME` in the ignored local `.env`, then start Auth. Use an email
  not already assigned to another account. On startup `bootstrap_admin()`
  (`app/routes/auth.py`) creates the account with an Argon2 hash and the
  `super_admin` role **only when the email is not in the database yet** — it never
  overwrites an existing account or password. The database therefore stores only
  the hash; the plaintext credential lives in `.env`, which is gitignored and must
  stay out of Git.
- Keep the `BOOTSTRAP_ADMIN_*` values in `.env` for as long as you want Auth to
  re-provision the Super Admin automatically on a fresh database (the normal local
  setup). This deployment's Super Admin signs in at `POST /admin/auth/login` with
  username `admin` (database email `admin@wildnote.local`). To rotate that
  password, either use the forgot-password OTP flow above, or delete the admin row
  and restart Auth so bootstrap re-creates it from the `.env` values.

Customer email/password and Google/Facebook login are unchanged.

For older databases, also run
`../../wildnote_database/migrations/003_admin_workflow_tables.sql` after `002`.
It restores the four tables already defined in `wildnote_database.sql`:
species proposals, content reports, support tickets and ticket messages, with
their constraints, indexes and grants. The Admin dashboard queries proposals;
a missing table causes HTTP 500 even when admin sign-in succeeds. This migration
preserves existing data and may be run again; do not reimport the entire baseline
over a populated database to fix missing tables.

Run `../../wildnote_database/migrations/004_user_profile_and_sessions.sql`
after `003`. It adds persistent `phone`/`location` profile fields, a
`session_version` used to invalidate old access JWTs, the one-use account deletion
token table, and the `delete` OTP purpose. The migration is additive and
idempotent; it preserves existing users and profile data.

## Architecture

File layout follows the team's three flow diagrams (Register & Verify OTP,
Login, Middleware Token Verified):

```
app/
├── main.py                  # app wiring: CORS, error handlers, routers, /health
├── config.py                # .env loader (SMTP, JWT, TTL, admin bootstrap)
├── db_setup.py              # PostgreSQL search_path=auth + id-type self-heal
├── models_auth.py           # OTP / refresh-token / reset-token tables
├── core/                    # ── building blocks called by the routes ──
│   ├── otp_generation.py    # ① mint + digest OTP codes
│   ├── email_sender.py      # ① send OTP by Gmail SMTP (console in dev mode)
│   ├── security.py          # ①② Argon2 password hash/verify + opaque tokens
│   ├── jwt_handler.py       # ②③ create/decode JWT + token "middleware"
│   │                        #    (get_current_user / require_admin)
│   ├── errors.py            # {code, message} contract + ApiError
├── db/
│   ├── database.py          # engine/Session/Base
│   └── models_user.py       # User + RBAC tables ("model-auth" in diagrams)
└── routes/
    ├── auth.py              # ① register, verify-otp, resend, forgot/reset
    │                        # ② login, refresh, logout, /auth/me
    │                        #    + admin user management (super admin gate)
    └── schemas.py           # camelCase request/response DTOs
```

Flow → module mapping (①②③ = the three diagrams):

| Flow | Steps | Modules involved |
|---|---|---|
| ① Register & Verify OTP | check duplicate → hash password → mint OTP → send email → save pending user; verify code, check TTL/attempts → `is_verified=True`, consume OTP | `routes/auth.py` → `core/otp_generation.py`, `core/email_sender.py`, `core/security.py`
| ② Login | lookup user → verify password → 401 on mismatch → mint JWT (admin rights come from the DB role table) | `routes/auth.py` → `core/security.py`, `core/jwt_handler.py` |
| ③ Middleware Token Verified | `Authorization: Bearer <token>` → decode + expiry + active-user check → let through or 401 | `core/jwt_handler.py` (`get_current_user`, wired per-route via `Depends`); other services (community, biodiversity, …) reuse the same module with the shared `JWT_SECRET_KEY` |

Extensions beyond the diagrams (required by the frontend contract):
refresh-token rotation with reuse detection, `session_version` verification
across microservices, resend and forgot-password cooldowns, forgot/reset
password, DB-backed avatar delivery, admin endpoints, OTP rate limits.

## Endpoints

Every error body is `{"code": "...", "message": "..."}` (codes match the
mobile client's `AUTH_ERROR_MESSAGES`). Responses are camelCase.

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| POST | `/auth/register` | `{email, password, displayName}` | `201 {userId}` | `EMAIL_TAKEN` 409, `PASSWORD_TOO_WEAK` 422, `VALIDATION_ERROR` 422 |
| POST | `/auth/login` | `{email, password}` | `{user, tokens}` | `INVALID_CREDENTIALS` 401, `EMAIL_NOT_VERIFIED` 403, `ACCOUNT_DISABLED` 403 |
| POST | `/admin/auth/login` | `{username, password}` | `{user, tokens}` | `INVALID_CREDENTIALS` 401, `ACCOUNT_DISABLED` 403 |
| POST | `/admin/users` | `{username, email, displayName, password, roleCode}` + Super Admin bearer | `201 {userId, username, email, role, verificationEmailQueued:false, note}` | `FORBIDDEN` 403, duplicate username/email 409 |
| POST | `/auth/verify-otp` | `{email, otp, purpose}` | signup session · reset token · delete token | `OTP_INVALID` 400, `OTP_EXPIRED` 400, `TOO_MANY_ATTEMPTS` 429 |
| POST | `/auth/resend-otp` | `{email, purpose}` | `200` | `RESEND_TOO_FAST` 429, `UNKNOWN` 404 (signup only) |
| POST | `/auth/forgot-password` | `{email}` | `200` (always — no email disclosure; silent 60 s cooldown) | — |
| POST | `/auth/refresh` | `{refreshToken}` | `TokenPair` (rotated) | `REFRESH_INVALID` 400 |
| POST | `/auth/logout` | `{refreshToken}` | `200` (idempotent — immediate revocation) | — |
| POST | `/auth/reset-password` | `{resetToken, newPassword}` | `200` | `RESET_TOKEN_INVALID` 400, `PASSWORD_TOO_WEAK` 422 |
| GET | `/auth/me` | `Authorization: Bearer` | `User` | `UNAUTHORIZED` 401 |
| PATCH | `/auth/me` | `{displayName?, avatarUrl?, phone?, location?}` | `User` | `UNAUTHORIZED` 401 |
| POST | `/auth/me/avatar` (`/base64`) | Multipart file or `{dataUrl}` + Bearer token | `{avatarUrl}` (`/auth/users/{id}/avatar?v=...`) | `UNAUTHORIZED` 401, 413/415 |
| GET | `/auth/users/{user_id}/avatar` | — | Image bytes (`Cache-Control: public, max-age=300`) | 404 |
| POST | `/auth/me/delete-code` | Bearer token | `200` and email OTP | `RESEND_TOO_FAST` 429 |
| DELETE | `/auth/me` | `{deletionToken}` + Bearer token | deleted account summary | `DELETE_TOKEN_INVALID` 400 |
| GET/PATCH | `/admin/users[/{id}]` | Bearer (super admin) | user lists / `AdminUser` | `FORBIDDEN` 403 |
| POST | `/admin/users/{id}/deactivate\|activate` | Bearer (super admin) | `{message, userId}` | `FORBIDDEN` 403 |

Shapes: `User = {id, email, displayName, role, emailVerified, avatarUrl, phone, location}`,
`TokenPair = {accessToken, refreshToken, expiresIn}` (seconds),
`AuthSession = {user, tokens}`.
`role` is mapped from the DB RBAC codes: `customer → CITIZEN`,
`science_moderator → SCIENCE_MOD`, `community_manager → COMMUNITY_MGR`,
`super_admin → SUPER_ADMIN`.

Security notes:
- Only access-token-protected endpoints answer **401**; `/auth/refresh`
  and `/auth/reset-password` answer **400** on bad tokens so the mobile
  axios interceptor cannot enter a refresh retry loop.
- Refresh tokens rotate. Replaying a rotated token revokes the whole
  token family **and** increments `session_version` (invalidating active
  access JWTs immediately); logout/password-reset revocations do not
  trigger reuse detection, and password reset also bumps `session_version`.
- `session_version` (`ver` JWT claim) is verified across `service_auth`,
  `service_ai_vision`, `service_biodiversity`, `service_community`, and
  `service_chatbot`.
- OTP: 6 digits, TTL 5 min, max 3 wrong attempts, 60 s resend cooldown
  (including silent cooldown on `/auth/forgot-password`).
- Sign-out cooldown: disabled by default (`AUTH_SIGNOUT_COOLDOWN_DAYS=0`);
  `/auth/logout` always allows immediate sign-out on both web and mobile.
- Passwords: >=8 chars with at least one letter and one number
  (mirrors the app's PasswordRules). Hashed with Argon2 (pwdlib).

## Setup

> `infrastructure/` (hạ tầng PostgreSQL) thuộc một thành viên khác trong
> nhóm — bộ script chung 00–04 **không chỉnh sửa**. Service chỉ sở hữu riêng
> script `infrastructure/postgres/sql/05_auth_otp_codes.sql` (tạo
> `auth.otp_codes`, thêm cột `refresh_tokens.replaced_by`) — đã được xếp
> chung vào folder sql của infra (đánh số tiếp ngay sau 01–04) để cả bộ
> chạy cùng nơi, tránh bỏ sót. Ngoài ra, khi khởi động service còn tự
> đối chiếu kiểu cột id trong schema `auth` với contract model
> (xem `app/db_setup.py`) nên không cần đụng vào script bên infra.

1. Start PostgreSQL and load the schema (once), from
   `infrastructure/postgres` — see its `README_WINDOWS.md`:

   ```
   docker compose up -d
   # run 01, 02, 03, 04, 05 theo README_WINDOWS.md của infra
   ```

   Script 05 (auth service sở hữu) nằm chung trong `infrastructure/postgres/sql`
   — nếu đã chạy xong 01–04, áp dụng riêng nó (từ thư mục `infrastructure/postgres`):

   ```
   docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /init-sql/05_auth_otp_codes.sql'
   ```

2. Configure the service:

   ```
   cd backend_services/service_auth
   copy .env.example .env      # set the same PostgreSQL password as infrastructure/postgres/.env
                               # set a long random JWT_SECRET_KEY
   ```

   If `.env` already exists, update these values in place rather than
   overwriting any existing local settings.

3. Create the virtualenv and install:

   ```
   py -3.10 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. Run:

   ```
   .venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

   (``--host 0.0.0.0`` is REQUIRED for testing from a physical phone —
   without it uvicorn only listens on 127.0.0.1 and the LAN gets
   "Cannot reach the server".)
   ```

### Send OTP through Gmail

The sample configuration uses Gmail SMTP over STARTTLS on `smtp.gmail.com:587`.
Set `SMTP_USER` to the sending Gmail address, `SMTP_PASSWORD` to that account's
16-character Google App Password, and `SMTP_FROM` to the same address. Do not
use the normal Google password and do not put the App Password in the frontend.
Google requires 2-Step Verification before an App Password can be created.

The sample sets `AUTH_DEV_MODE=0`, so OTPs go to the recipient's email inbox.
Set `AUTH_DEV_MODE=1` only when intentionally using the console-only local
flow. If real delivery is enabled but SMTP credentials are missing, the auth
service reports a configuration error instead of silently printing a code.

Notes:
- `app/db/` is intentionally untouched — unqualified legacy models
  resolve into the `auth` schema via the `search_path` set in
  `app/db_setup.py`.
- PostgreSQL schema is owned by the SQL scripts (no `create_all`).
  With a SQLite `DATABASE_URL` (local experiments only) the service
  falls back to auto-creating its tables.
- The auth `.env.example` matches the local PostgreSQL Compose credentials and
  also provides `DB_*` values used by the biodiversity, AI vision, and community
  services and their seed scripts. Keep the actual `.env` files out of Git.
- `AUTH_DEV_MODE=1` prints OTP codes to the console
  (`[DEV OTP] email (purpose): code`); `AUTH_DEV_MODE=0` sends through SMTP.

## Connect the mobile app

In `frontend_app/.env`:

```
EXPO_PUBLIC_USE_MOCK=0
EXPO_PUBLIC_API_URL=http://<your-LAN-IP>:8000
```

Use the machine's LAN IP when testing on a physical phone (localhost
only works in an emulator running on the same machine).

Admin tests also cover username login without signup OTP, normalized duplicate
usernames/emails, Super Admin-only provisioning, disabled accounts, password
recovery and refresh-token revocation, and preventing self-demotion of Super Admin.
Tests run on SQLite automatically (schema qualification is disabled for
sqlite URLs).
