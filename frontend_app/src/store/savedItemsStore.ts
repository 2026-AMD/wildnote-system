// savedItemsStore
import { create } from 'zustand';

import { getItem, removeItem, setItem } from '../storage/persist';
import { SavedScan } from '../types/app';

const LEGACY_STORAGE_KEY = 'wildnote.savedItems';

function storageKeyForUser(userId: string | null): string {
  return userId ? `${LEGACY_STORAGE_KEY}.${userId}` : LEGACY_STORAGE_KEY;
}

interface SavedPayload {
  savedPosts: Record<string, boolean>;
  savedScans: Record<string, SavedScan>;
}

interface SavedItemsState {
  currentUserId: string | null;
  savedPosts: Record<string, boolean>;
  savedScans: Record<string, SavedScan>;
  hydrated: boolean;
  hydrate: (userId?: string | null) => Promise<void>;
  clearSavedItems: () => void;
  toggleSavePost: (postId: string) => void;
  toggleSaveScan: (scan: SavedScan) => void;
}

function persist(userId: string | null, state: SavedPayload): void {
  if (!userId) return;
  setItem(storageKeyForUser(userId), JSON.stringify(state)).catch(() => {});
}

export const useSavedItemsStore = create<SavedItemsState>((set, get) => ({
  currentUserId: null,
  savedPosts: {},
  savedScans: {},
  hydrated: false,

  hydrate: async (userId) => {
    removeItem(LEGACY_STORAGE_KEY).catch(() => {});
    const resolvedUserId = userId !== undefined ? userId : get().currentUserId;
    if (!resolvedUserId) {
      set({ currentUserId: null, savedPosts: {}, savedScans: {}, hydrated: true });
      return;
    }
    set({ currentUserId: resolvedUserId });
    const raw = await getItem(storageKeyForUser(resolvedUserId));
    if (raw) {
      try {
        const saved = JSON.parse(raw) as Partial<SavedPayload>;
        set({
          savedPosts: saved.savedPosts ?? {},
          savedScans: saved.savedScans ?? {},
          hydrated: true,
        });
      } catch {
        set({ savedPosts: {}, savedScans: {}, hydrated: true });
      }
    } else {
      set({ savedPosts: {}, savedScans: {}, hydrated: true });
    }
  },

  clearSavedItems: () => {
    set({ currentUserId: null, savedPosts: {}, savedScans: {}, hydrated: true });
  },

  toggleSavePost: (postId) => {
    const savedPosts = { ...get().savedPosts, [postId]: !get().savedPosts[postId] };
    set({ savedPosts });
    persist(get().currentUserId, { savedPosts, savedScans: get().savedScans });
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
    persist(get().currentUserId, { savedPosts: get().savedPosts, savedScans });
  },
}));
