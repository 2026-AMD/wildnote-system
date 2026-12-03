import { create } from 'zustand';

import { driver } from '@/api/drivers';
import { ApiError, setAuthToken, setUnauthorizedHandler } from '@/lib/api';
import type { SessionUser } from '@/types';

const STORAGE_KEY = 'wildnote_admin_session';
let refreshTimer: ReturnType<typeof setTimeout> | null = null;
let refreshInFlight: Promise<boolean> | null = null;

function scheduleSilentRefresh(expiresIn: number, refresh: () => Promise<boolean>) {
  if (refreshTimer) clearTimeout(refreshTimer);
  const delay = Math.max((expiresIn - 60) * 1000, 10_000);
  refreshTimer = setTimeout(() => {
    void refresh();
  }, delay);
}

interface StoredSession {
  user: SessionUser;
  accessToken: string;
  refreshToken: string;
}

function readStored(): StoredSession | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as StoredSession) : null;
  } catch {
    return null;
  }
}

function writeStored(session: StoredSession | null) {
  if (session) {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    localStorage.removeItem(STORAGE_KEY);
  } else {
    sessionStorage.removeItem(STORAGE_KEY);
    localStorage.removeItem(STORAGE_KEY);
  }
}

interface AuthState {
  status: 'loading' | 'authenticated' | 'unauthenticated';
  user: SessionUser | null;
  loginError: string | null;
  loggingIn: boolean;
  permissionCodes: string[];
  permissionsError: string | null;

  hydrate: () => void;
  refreshTokens: () => Promise<boolean>;
  refreshPermissions: () => Promise<void>;
  login: (username: string, password: string) => Promise<boolean>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  status: 'loading',
  user: null,
  loginError: null,
  loggingIn: false,
  permissionCodes: [],
  permissionsError: null,

  async refreshTokens() {
    if (refreshInFlight) return refreshInFlight;
    refreshInFlight = (async () => {
      const stored = readStored();
      if (!stored?.refreshToken) {
        if (refreshTimer) {
          clearTimeout(refreshTimer);
          refreshTimer = null;
        }
        writeStored(null);
        setAuthToken(null);
        set({
          status: 'unauthenticated',
          user: null,
          permissionCodes: [],
          permissionsError: null,
        });
        return false;
      }
      try {
        const tokens = await driver.refreshSession(stored.refreshToken);
        const refreshed: StoredSession = { ...stored, ...tokens };
        writeStored(refreshed);
        setAuthToken(refreshed.accessToken);
        scheduleSilentRefresh(tokens.expiresIn, () => get().refreshTokens());
        return true;
      } catch (error) {
        if (refreshTimer) {
          clearTimeout(refreshTimer);
          refreshTimer = null;
        }
        setAuthToken(null);
        if (error instanceof ApiError && error.status === 400) {
          writeStored(null);
        }
        set({
          status: 'unauthenticated',
          user: null,
          permissionCodes: [],
          permissionsError: null,
          loginError: error instanceof Error ? error.message : 'Your session expired. Please sign in again.',
        });
        return false;
      } finally {
        refreshInFlight = null;
      }
    })();
    return refreshInFlight;
  },

  async refreshPermissions() {
    if (get().status !== 'authenticated') return;
    try {
      const permissionCodes = await driver.getMyPermissionCodes();
      set({ permissionCodes, permissionsError: null });
    } catch {
      // Keep existing permissionCodes on transient network error
    }
  },

  hydrate() {
    const stored = readStored();
    if (stored) {
      set({ status: 'loading', user: stored.user });
      void (async () => {
        const ok = await get().refreshTokens();
        if (!ok) return;
        const latest = readStored();
        const activeUser = latest?.user ?? stored.user;
        try {
          const permissionCodes = await driver.getMyPermissionCodes();
          set({
            status: 'authenticated',
            user: activeUser,
            permissionCodes,
            permissionsError: null,
          });
        } catch (error) {
          set({
            status: 'authenticated',
            user: activeUser,
            permissionCodes: [],
            permissionsError: error instanceof Error ? error.message : 'Could not load permissions.',
          });
        }
      })();
    } else {
      set({ status: 'unauthenticated', user: null, permissionCodes: [], permissionsError: null });
    }
  },

  async login(username, password) {
    set({ loggingIn: true, loginError: null });
    try {
      const session = await driver.login(username, password);
      const stored: StoredSession = {
        user: session.user,
        accessToken: session.tokens.accessToken,
        refreshToken: session.tokens.refreshToken,
      };
      writeStored(stored);
      setAuthToken(stored.accessToken);
      scheduleSilentRefresh(session.tokens.expiresIn, () => get().refreshTokens());
      const permissionCodes = await driver.getMyPermissionCodes();
      set({
        status: 'authenticated',
        user: session.user,
        permissionCodes,
        permissionsError: null,
        loggingIn: false,
      });
      return true;
    } catch (error) {
      if (refreshTimer) {
        clearTimeout(refreshTimer);
        refreshTimer = null;
      }
      const message =
        error instanceof Error ? error.message : 'Login failed. Please try again.';
      writeStored(null);
      setAuthToken(null);
      set({
        status: 'unauthenticated',
        user: null,
        permissionCodes: [],
        permissionsError: null,
        loginError: message,
        loggingIn: false,
      });
      return false;
    }
  },

  async logout() {
    if (refreshTimer) {
      clearTimeout(refreshTimer);
      refreshTimer = null;
    }
    const stored = readStored();
    if (stored?.refreshToken) {
      try {
        await driver.logout(stored.refreshToken);
      } catch {
        // Clear local session regardless of network/server state
      }
    }
    writeStored(null);
    setAuthToken(null);
    set({
      status: 'unauthenticated',
      user: null,
      permissionCodes: [],
      permissionsError: null,
      loginError: null,
    });
  },
}));

setUnauthorizedHandler(() => useAuthStore.getState().refreshTokens());
