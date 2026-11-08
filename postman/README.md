# Postman

Import `Wildnote Local API.postman_collection.json` and `Wildnote Local.postman_environment.json`. The service ports are auth `8000`, AI vision `8002`, biodiversity `8003`, community `8004`, and chatbot `8005`. Each FastAPI service exposes `/docs` and `/openapi.json`.

For real OTP, keep `AUTH_DEV_MODE=0` and configure Gmail SMTP in `backend_services/service_auth/.env`. Register a user, read the 6-digit code from that user's mailbox, enter it in the `otp` environment variable, then verify. For the bootstrapped Super Admin, use the separate `Admin login` request (`POST /admin/auth/login`), set its `email` field to `admin`, and use the password configured in `backend_services/service_auth/.env`; this account is created verified and does not need signup OTP. After login, copy `tokens.accessToken` into `accessToken`; protected requests use it as Bearer auth.

Super Admin creates Science Moderator and Community Manager accounts with a username, temporary password and recovery email. They sign in immediately through `POST /admin/auth/login`; the email OTP is used only for password recovery. Share the temporary password securely and ask the administrator to reset it after sign-in. The Super Admin bootstrap credentials are never shipped in the collection.

Customer deletion is a three-request flow: request the deletion OTP, verify it with `purpose: "delete"`, then copy the returned `deletionToken` before calling `DELETE /auth/me`. The final request permanently removes the account and owned data.

AI `/health` reports readiness. The bundled vector index has 4,627 vectors covering all 249 catalog species; image inference uses the ViT/vector matcher unless `VISION_PROVIDER_URL` selects a remote provider. The provider is currently unset. The offline class map remains disabled because the ONNX model has 251 output classes while the catalog has 249 species.
