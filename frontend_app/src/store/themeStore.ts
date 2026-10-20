// themeStore — lựa chọn theme (light/dark/system), persist qua SecureStore
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import { create } from 'zustand';

import { ThemeMode } from '../theme/palettes';

const STORAGE_KEY = 'wildnote.theme.mode';

// SecureStore không chạy trên web — fallback in-memory khi dev web
const memory = new Map<string, string>();

async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') return memory.get(key) ?? null;
  return SecureStore.getItemAsync(key);
}

async function setItem(key: string, value: string): Promise<void> {
  if (Platform.OS === 'web') {
    memory.set(key, value);
    return;
  }
  await SecureStore.setItemAsync(key, value);
}

function isThemeMode(v: unknown): v is ThemeMode {
  return v === 'light' || v === 'dark' || v === 'system';
}

interface ThemeState {
  /** Lựa chọn của user; 'system' = theo cài đặt máy */
  mode: ThemeMode;
  hydrated: boolean;
  hydrate: () => Promise<void>;
  setMode: (mode: ThemeMode) => void;
}

export const useThemeStore = create<ThemeState>((set) => ({
  mode: 'light',
  hydrated: false,

  hydrate: async () => {
    const raw = await getItem(STORAGE_KEY);
    const mode = isThemeMode(raw) ? raw : 'light';
    set({ mode, hydrated: true });
  },

  setMode: (mode) => {
    set({ mode });
    setItem(STORAGE_KEY, mode).catch(() => {});
  },
}));
