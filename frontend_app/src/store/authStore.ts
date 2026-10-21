import { create } from 'zustand';

import * as api from '../api/auth';
import { setAuthTokenProvider, setUnauthorizedHandler } from '../api/client';
import { getDevOtpHint, isDevDriver } from '../api/drivers';
import { tokenStorage } from '../storage/tokenStorage';
import {
  ApiError,
  AuthSession,
  OtpPurpose,
  TokenPair,
  User,
  VerifyOtpResult,
} from '../types/auth';

export { getDevOtpHint, isDevDriver };

interface AuthState {
  status: 'loading' | 'unauthenticated' | 'authenticated';
  user: User | null;
  accessToken: string | null;

  initialize: () => Promise<void>;
  signUp: (email: string, password: string, displayName: string) => Promise<void>;
  signIn: (email: string, password: string) => Promise<void>;
  verifyOtp: (email: string, otp: string, purpose: OtpPurpose) => Promise<VerifyOtpResult>;
  startSession: (session: AuthSession) => Promise<void>;
  resendOtp: (email: string, purpose: OtpPurpose) => Promise<void>;
  resetPassword: (resetToken: string, newPassword: string) => Promise<void>;
  refreshTokens: () => Promise<boolean>;
  signOut: () => Promise<void>;
}

let refreshTimer: ReturnType<typeof setTimeout> | null = null;

function scheduleSilentRefresh(tokens: TokenPair, refresh: () => Promise<boolean>) {
  if (refreshTimer) clearTimeout(refreshTimer);
  const delay = Math.max((tokens.expiresIn - 60) * 1000, 10_000);
  refreshTimer = setTimeout(() => {
    void refresh();
  }, delay);
}

export const useAuthStore = create<AuthState>((set, get) => {
  async function applySession(session: AuthSession) {
    await tokenStorage.saveTokens(session.tokens);
    await tokenStorage.saveUser(session.user);
    set({
      status: 'authenticated',
      user: session.user,
      accessToken: session.tokens.accessToken,
    });
    scheduleSilentRefresh(session.tokens, () => get().refreshTokens());
  }

  async function clearSession() {
    if (refreshTimer) clearTimeout(refreshTimer);
    await tokenStorage.clear();
    set({ status: 'unauthenticated', user: null, accessToken: null });
  }

  return {
    status: 'loading',
    user: null,
    accessToken: null,

    async initialize() {
      try {
        const refreshToken = await tokenStorage.getRefreshToken();
        const cachedUser = await tokenStorage.getUser();
        if (!refreshToken || !cachedUser) {
          set({ status: 'unauthenticated' });
          return;
        }
        // Cho thấy user ngay, token sẽ được refresh ở dưới
        set({ status: 'authenticated', user: cachedUser });
        const ok = await get().refreshTokens();
        if (!ok) {
          set({ status: 'unauthenticated', user: null });
        }
      } catch {
        await clearSession();
      }
    },

    async signUp(email, password, displayName) {
      await api.register({ email, password, displayName });
    },

    async signIn(email, password) {
      const session = await api.login(email, password);
      await applySession(session);
    },

    async verifyOtp(email, otp, purpose) {
      // Không tự đăng nhập tại đây — màn VerificationSuccess sẽ gọi startSession
      // (mục đích reset chỉ trả về resetToken, không có session)
      return api.verifyOtp(email, otp, purpose);
    },

    async startSession(session) {
      await applySession(session);
    },

    async resendOtp(email, purpose) {
      await api.resendOtp(email, purpose);
    },

    async resetPassword(resetToken, newPassword) {
      await api.resetPassword(resetToken, newPassword);
    },

    async refreshTokens() {
      try {
        const refreshToken = await tokenStorage.getRefreshToken();
        if (!refreshToken) {
          await clearSession();
          return false;
        }
        const tokens = await api.refresh(refreshToken);
        await tokenStorage.saveTokens(tokens);
        set({ accessToken: tokens.accessToken });
        scheduleSilentRefresh(tokens, () => get().refreshTokens());
        return true;
      } catch {
        await clearSession();
        return false;
      }
    },

    async signOut() {
      const refreshToken = await tokenStorage.getRefreshToken();
      if (refreshToken) {
        try {
          await api.logout(refreshToken);
        } catch (error) {
          // Web chặn sign-out với tài khoản mới (SIGN_OUT_RESTRICTED):
          // GIỮ phiên và ném lỗi để UI hiển thị lý do. Các lỗi khác
          // (mạng, 500...) vẫn đăng xuất cục bộ như cũ.
          if (error instanceof ApiError && error.code === 'SIGN_OUT_RESTRICTED') {
            throw error;
          }
        }
      }
      await clearSession();
    },
  };
});

// Nối axios client với store (Bearer token + refresh khi 401)
setAuthTokenProvider(() => useAuthStore.getState().accessToken);
setUnauthorizedHandler(() => useAuthStore.getState().refreshTokens());
