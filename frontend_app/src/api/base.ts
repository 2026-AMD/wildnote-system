import { Platform } from 'react-native';

// Gateway duy nhat cua backend (mac dinh 8000) — tat ca auth, AI vision, biodiversity,
// community, chatbot deu di qua mot cong nay (xem backend_services/run-local.ps1).
const envApiUrl = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(
  /\/+$/,
  '',
);

// Khi chay Web tren cung may dev (localhost / 127.0.0.1), goi thang toi Gateway
// local (:8000) de khong phu thuoc tunnel va khong bi trang canh bao cua ngrok
// chan trong popup OAuth. Mobile App (Expo Go / native) luon dung EXPO_PUBLIC_API_URL.
const isLocalWeb =
  Platform.OS === 'web' &&
  typeof window !== 'undefined' &&
  (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1');

export const API_BASE = isLocalWeb ? 'http://localhost:8000' : envApiUrl;

// Ngrok free tra ve trang canh bao HTML (ERR_NGROK_6024) cho request browser
// thieu header nay, khong co CORS header -> web goi API that bai. Native client
// (Expo Go) khong bi anh huong, nhung gui them header nay van on (ngrok bo qua).
export const NGROK_SKIP_HEADERS: Record<string, string> = API_BASE.includes('ngrok')
  ? { 'ngrok-skip-browser-warning': '1' }
  : {};
