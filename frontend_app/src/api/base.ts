import { Platform } from 'react-native';

const RAW_API_BASE = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(
  /\/+$/,
  '',
);

const isLocalWebBrowser =
  Platform.OS === 'web' &&
  typeof window !== 'undefined' &&
  (window.location?.hostname === 'localhost' || window.location?.hostname === '127.0.0.1');

// Gateway duy nhat cua backend (mac dinh 8000) — tat ca auth, AI vision, biodiversity,
// community, chatbot deu di qua mot cong nay (xem backend_services/run-local.ps1).
// Tren web chay local (localhost/127.0.0.1), goi truc tiep local gateway thay vi qua ngrok
// vi the <img> khong gui duoc header ngrok-skip-browser-warning -> dinh ERR_NGROK_6024.
export const API_BASE =
  isLocalWebBrowser && RAW_API_BASE.includes('ngrok') ? 'http://localhost:8000' : RAW_API_BASE;

// OAuth (Google/Facebook) van can callback URL public (ngrok/https) de khop OAUTH_PUBLIC_URL.
export const OAUTH_API_BASE = RAW_API_BASE;

// Ngrok free tra ve trang canh bao HTML (ERR_NGROK_6024) cho request browser
// thieu header nay, khong co CORS header -> web goi API that bai. Native client
// (Expo Go) khong bi anh huong, nhung gui them header nay van on (ngrok bo qua).
export const NGROK_SKIP_HEADERS: Record<string, string> = API_BASE.includes('ngrok')
  ? { 'ngrok-skip-browser-warning': '1' }
  : {};

export const OAUTH_NGROK_SKIP_HEADERS: Record<string, string> = OAUTH_API_BASE.includes('ngrok')
  ? { 'ngrok-skip-browser-warning': '1' }
  : {};
