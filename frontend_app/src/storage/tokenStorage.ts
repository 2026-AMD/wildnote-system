import { Platform } from 'react-native';

import { getItem, removeItem, setItem } from './persist';

import { TokenPair, User } from '../types/auth';

const KEYS = {
  accessToken: 'wildnote.accessToken',
  refreshToken: 'wildnote.refreshToken',
  user: 'wildnote.user',
} as const;

export const tokenStorage = {
  async saveTokens(tokens: TokenPair): Promise<void> {
    await setItem(KEYS.accessToken, tokens.accessToken);
    await setItem(KEYS.refreshToken, tokens.refreshToken);
  },

  async getAccessToken(): Promise<string | null> {
    return getItem(KEYS.accessToken);
  },

  async getRefreshToken(): Promise<string | null> {
    return getItem(KEYS.refreshToken);
  },

  async saveUser(user: User): Promise<void> {
    const safeUser =
      Platform.OS !== 'web' &&
      user.avatarUrl &&
      (user.avatarUrl.startsWith('data:') || user.avatarUrl.length > 512)
        ? { ...user, avatarUrl: null }
        : user;
    await setItem(KEYS.user, JSON.stringify(safeUser));
  },

  async getUser(): Promise<User | null> {
    const raw = await getItem(KEYS.user);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  },

  async clear(): Promise<void> {
    await removeItem(KEYS.accessToken);
    await removeItem(KEYS.refreshToken);
    await removeItem(KEYS.user);
  },
};
