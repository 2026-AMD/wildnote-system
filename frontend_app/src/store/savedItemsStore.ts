// savedItemsStore
import { create } from 'zustand';

import { getItem, setItem } from '../storage/persist';
import { SavedScan } from '../types/app';

const STORAGE_KEY = 'wildnote.savedItems';

interface SavedPayload {
  savedPosts: Record<string, boolean>;
  savedScans: Record<string, SavedScan>;
}

interface SavedItemsState {
  savedPosts: Record<string, boolean>;
  savedScans: Record<string, SavedScan>;
  hydrated: boolean;
  hydrate: () => Promise<void>;
  toggleSavePost: (postId: string) => void;
  toggleSaveScan: (scan: SavedScan) => void;
}

function persist(state: SavedPayload): void {
  setItem(STORAGE_KEY, JSON.stringify(state)).catch(() => {});
}

export const useSavedItemsStore = create<SavedItemsState>((set, get) => ({
  savedPosts: {},
  savedScans: {},
  hydrated: false,

  hydrate: async () => {
    const raw = await getItem(STORAGE_KEY);
    if (raw) {
      try {
        const saved = JSON.parse(raw) as Partial<SavedPayload>;
        set({
          savedPosts: saved.savedPosts ?? {},
          savedScans: saved.savedScans ?? {},
          hydrated: true,
        });
      } catch {
        set({ hydrated: true });
      }
    } else {
      set({ hydrated: true });
    }
  },

  toggleSavePost: (postId) => {
    const savedPosts = { ...get().savedPosts, [postId]: !get().savedPosts[postId] };
    set({ savedPosts });
    persist({ savedPosts, savedScans: get().savedScans });
  },

  toggleSaveScan: (scan) => {
    const prev = get().savedScans[scan.speciesId];
    const savedScans = { ...get().savedScans };
    if (prev) {
      delete savedScans[scan.speciesId];
    } else {
      savedScans[scan.speciesId] = scan;
    }
    set({ savedScans });
    persist({ savedPosts: get().savedPosts, savedScans });
  },
}));
