# Wildnote Authentication Service (service_auth)

FastAPI microservice implementing the auth contract used by
`frontend_app` (folder `src/features/authen` + `src/api/drivers`).
Runs against the shared PostgreSQL database (`auth` schema) defined in
`infrastructure/postgres`.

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

> `infrastructure/` (hạ tầng PostgreSQL, script 00–04) thuộc một thành viên
> khác trong nhóm — **không chỉnh sửa**. Service chỉ sở hữu script riêng
> `sql/05_auth_otp_codes.sql` (tạo `auth.otp_codes`, thêm cột
> `refresh_tokens.replaced_by`). Ngoài ra, khi khởi động service còn tự
> đối chiếu kiểu cột id trong schema `auth` với contract model
> (xem `app/db_setup.py`) nên không cần đụng vào script bên infra.

1. Start PostgreSQL and load the schema (once), from
   `infrastructure/postgres` — see its `README_WINDOWS.md`:

   ```
   docker compose up -d
   # run 01, 02, 03, 04 theo README_WINDOWS.md của infra
   ```

   Then apply the auth-owned script (from anywhere — it is mounted or you
   can pipe it in):

   ```
   docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1' < backend_services/service_auth/sql/05_auth_otp_codes.sql
   ```

2. Configure the service:

   ```
   cd backend_services/service_auth
   copy .env.example .env      # then edit DATABASE_URL / JWT_SECRET_KEY
   ```

3. Create the virtualenv and install:

   ```
   py -3.10 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. Run:

   ```
   .venv\Scripts\uvicorn app.main:app --reload --port 8000
   ```

Notes:
- `app/db/` is intentionally untouched — unqualified legacy models
  resolve into the `auth` schema via the `search_path` set in
  `app/db_setup.py`.
- PostgreSQL schema is owned by the SQL scripts (no `create_all`).
  With a SQLite `DATABASE_URL` (local experiments only) the service
  falls back to auto-creating its tables.
- `AUTH_DEV_MODE=1` (default) prints OTP codes to the console
  (`[DEV OTP] email (purpose): code`) instead of sending email; set
  SMTP_* and `AUTH_DEV_MODE=0` for real delivery.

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
