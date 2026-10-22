// themeStore
import { create } from 'zustand';

import { getItem, setItem } from '../storage/persist';
import { ThemeMode } from '../theme/palettes';

const STORAGE_KEY = 'wildnote.theme.mode';

function isThemeMode(v: unknown): v is ThemeMode {
  return v === 'light' || v === 'dark' || v === 'system';
}

interface ThemeState {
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
