import { create } from 'zustand';
import { Platform } from 'react-native';

import * as api from '../api/auth';
import { setAuthTokenProvider, setUnauthorizedHandler } from '../api/client';
import { getDevOtpHint, isDevDriver } from '../api/drivers';
import { tokenStorage } from '../storage/tokenStorage';
import { removeItem } from '../storage/persist';
import { useCitizenStore } from './citizenStore';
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
  guest: boolean;
  paywallOpen: boolean;
  paywallReason: 'scan' | 'community';
  resumeAfterAuth: 'scan' | null;

  initialize: () => Promise<void>;
  signUp: (email: string, password: string, displayName: string) => Promise<void>;
  signIn: (email: string, password: string) => Promise<void>;
  verifyOtp: (email: string, otp: string, purpose: OtpPurpose) => Promise<VerifyOtpResult>;
  startSession: (session: AuthSession) => Promise<void>;
  resendOtp: (email: string, purpose: OtpPurpose) => Promise<void>;
  resetPassword: (resetToken: string, newPassword: string) => Promise<void>;
  refreshTokens: () => Promise<boolean>;
  updateUser: (user: User) => Promise<void>;
  requestDeletionCode: () => Promise<void>;
  deleteAccount: (deletionToken: string) => Promise<void>;
  signOut: () => Promise<void>;
  setPaywallOpen: (v: boolean, reason?: 'scan' | 'community') => void;
  startAuthFlow: (resume?: 'scan') => void;
  clearResumeAfterAuth: () => void;
}

let refreshTimer: ReturnType<typeof setTimeout> | null = null;
let refreshInFlight: Promise<boolean> | null = null;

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
    useCitizenStore.getState().syncWithUser(session.user);
    scheduleSilentRefresh(session.tokens, () => get().refreshTokens());
  }

  async function clearSession() {
    if (refreshTimer) clearTimeout(refreshTimer);
    await tokenStorage.clear();
    set({ status: 'unauthenticated', user: null, accessToken: null });
    useCitizenStore.getState().resetProfile();
  }

  return {
    status: 'loading',
    user: null,
    accessToken: null,
    guest: false,
    paywallOpen: false,
    paywallReason: 'scan',
    resumeAfterAuth: null,

    async initialize() {
      try {
        const refreshToken = await tokenStorage.getRefreshToken();
        const cachedUser = await tokenStorage.getUser();
        if (!refreshToken || !cachedUser) {
          set({ status: 'unauthenticated', guest: Platform.OS === 'web' });
          return;
        }
        set({ status: 'authenticated', user: cachedUser });
        useCitizenStore.getState().syncWithUser(cachedUser);
        const ok = await get().refreshTokens();
        if (!ok) {
          set({ status: 'unauthenticated', user: null });
          return;
        }
        const token = get().accessToken;
        if (token) {
          try {
            const freshUser = await api.me(token);
            await get().updateUser(freshUser);
          } catch {
            // Keep cached user on transient /auth/me failure
          }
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
      if (refreshInFlight) return refreshInFlight;
      refreshInFlight = (async () => {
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
        } finally {
          refreshInFlight = null;
        }
      })();
      return refreshInFlight;
    },

    async updateUser(user) {
      await tokenStorage.saveUser(user);
      set({ user });
      useCitizenStore.getState().syncWithUser(user);
    },

    async requestDeletionCode() {
      const accessToken = get().accessToken;
      if (!accessToken) throw new ApiError('UNAUTHORIZED', 'Please sign in to continue.', 401);
      await api.requestDeletionCode(accessToken);
    },

    async deleteAccount(deletionToken) {
      const accessToken = get().accessToken;
      if (!accessToken) throw new ApiError('UNAUTHORIZED', 'Please sign in to continue.', 401);
      const userId = get().user?.id;
      await api.deleteAccount(accessToken, deletionToken);
      await clearSession();
      if (userId) {
        await Promise.all([
          removeItem(`wildnote.profile.${userId}`),
          removeItem(`wildnote.journal.${userId}`),
          removeItem(`wildnote.observations.${userId}`),
          removeItem(`wildnote.user_posts_v1.${userId}`),
          removeItem(`wildnote.savedItems.${userId}`),
        ]);
      }
      set({ guest: Platform.OS === 'web', paywallOpen: false, resumeAfterAuth: null });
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
      set({ guest: Platform.OS === 'web', paywallOpen: false, resumeAfterAuth: null });
    },

    setPaywallOpen: (v, reason) =>
      set({ paywallOpen: v, paywallReason: reason ?? 'scan' }),

    startAuthFlow(resume) {
      set({
        guest: false,
        paywallOpen: false,
        resumeAfterAuth: resume ?? null,
        status: 'unauthenticated',
      });
    },

    clearResumeAfterAuth: () => set({ resumeAfterAuth: null }),
  };
});

setAuthTokenProvider(() => useAuthStore.getState().accessToken);
setUnauthorizedHandler(() => useAuthStore.getState().refreshTokens());
