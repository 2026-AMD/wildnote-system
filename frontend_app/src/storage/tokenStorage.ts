import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

import { TokenPair, User } from '../types/auth';

const KEYS = {
  accessToken: 'wildnote.accessToken',
  refreshToken: 'wildnote.refreshToken',
  user: 'wildnote.user',
} as const;

// SecureStore không chạy trên web — fallback in-memory khi dev web
const memory = new Map<string, string>();

async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') {
    return memory.get(key) ?? null;
  }
  return SecureStore.getItemAsync(key);
}

async function setItem(key: string, value: string): Promise<void> {
  if (Platform.OS === 'web') {
    memory.set(key, value);
    return;
  }
  await SecureStore.setItemAsync(key, value);
}

async function removeItem(key: string): Promise<void> {
  if (Platform.OS === 'web') {
    memory.delete(key);
    return;
  }
  await SecureStore.deleteItemAsync(key);
}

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
    await setItem(KEYS.user, JSON.stringify(user));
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
