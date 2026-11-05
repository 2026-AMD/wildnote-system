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
Existing email accounts are not automatically linked. Admin sign-in is unchanged.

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
refresh-token rotation with reuse detection, resend cooldown, forgot/reset
password, sign-out cooldown, admin endpoints, OTP rate limits.

## Endpoints

Every error body is `{"code": "...", "message": "..."}` (codes match the
mobile client's `AUTH_ERROR_MESSAGES`). Responses are camelCase.

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| POST | `/auth/register` | `{email, password, displayName}` | `201 {userId}` | `EMAIL_TAKEN` 409, `PASSWORD_TOO_WEAK` 422, `VALIDATION_ERROR` 422 |
| POST | `/auth/login` | `{email, password}` | `{user, tokens}` | `INVALID_CREDENTIALS` 401, `EMAIL_NOT_VERIFIED` 403, `ACCOUNT_DISABLED` 403 |
| POST | `/auth/verify-otp` | `{email, otp, purpose}` | signup: `{kind:"session", session}` · reset: `{kind:"reset", resetToken}` | `OTP_INVALID` 400, `OTP_EXPIRED` 400, `TOO_MANY_ATTEMPTS` 429 |
| POST | `/auth/resend-otp` | `{email, purpose}` | `200` | `RESEND_TOO_FAST` 429, `UNKNOWN` 404 (signup only) |
| POST | `/auth/forgot-password` | `{email}` | `200` (always — no email disclosure) | — |
| POST | `/auth/refresh` | `{refreshToken}` | `TokenPair` (rotated) | `REFRESH_INVALID` 400 |
| POST | `/auth/logout` | `{refreshToken}` | `200` (idempotent) | `SIGN_OUT_RESTRICTED` 403 — accounts younger than `AUTH_SIGNOUT_COOLDOWN_DAYS` (default 7 days) may not sign out yet |
| POST | `/auth/reset-password` | `{resetToken, newPassword}` | `200` | `RESET_TOKEN_INVALID` 400, `PASSWORD_TOO_WEAK` 422 |
| GET | `/auth/me` | `Authorization: Bearer` | `User` | `UNAUTHORIZED` 401 |
| PATCH | `/auth/me` | `{displayName?, avatarUrl?}` | `User` | `UNAUTHORIZED` 401 |
| GET/PATCH | `/admin/users[/{id}]` | Bearer (super admin) | user lists / `AdminUser` | `FORBIDDEN` 403 |
| POST | `/admin/users/{id}/deactivate\|activate` | Bearer (super admin) | `{message, userId}` | `FORBIDDEN` 403 |

Shapes: `User = {id, email, displayName, role, emailVerified}`,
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
  token family (theft detection); logout/password-reset revocations do
  not.
- OTP: 6 digits, TTL 5 min, max 3 wrong attempts, 60 s resend cooldown.
  Password reset revokes every active refresh token.
- Sign-out cooldown: an account younger than `AUTH_SIGNOUT_COOLDOWN_DAYS`
  (default 7 days) cannot call `/auth/logout` — answers
  `403 SIGN_OUT_RESTRICTED`. Set `0` to disable.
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

## Tests

```
.venv\Scripts\python -m pytest tests -q
```

34 tests cover the full contract: register/verify/login, OTP expiry and
lockout, resend cooldown, forgot/reset flow, refresh rotation with
reuse-detection, logout (incl. the 7-day sign-out cooldown), `/auth/me`
and the admin user management.
Tests run on SQLite automatically (schema qualification is disabled for
sqlite URLs).
