import { create } from 'zustand';

import { driver } from '@/api/drivers';
import { ApiError, setAuthToken } from '@/lib/api';
import type { SessionUser } from '@/types';

const STORAGE_KEY = 'wildnote_admin_session';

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
        try {
          const tokens = await driver.refreshSession(stored.refreshToken);
          const refreshed: StoredSession = { ...stored, ...tokens };
          writeStored(refreshed);
          setAuthToken(refreshed.accessToken);
          try {
            const permissionCodes = await driver.getMyPermissionCodes();
            set({
              status: 'authenticated',
              user: refreshed.user,
              permissionCodes,
              permissionsError: null,
            });
          } catch (error) {
            set({
              status: 'authenticated',
              user: refreshed.user,
              permissionCodes: [],
              permissionsError: error instanceof Error ? error.message : 'Could not load permissions.',
            });
          }
        } catch (error) {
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
