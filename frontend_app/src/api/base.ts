// Gateway duy nhat cua backend (mac dinh 8000) — tat ca auth, AI vision, biodiversity,
// community, chatbot deu di qua mot cong nay (xem backend_services/run-local.ps1).
export const API_BASE = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(
  /\/+$/,
  '',
);
