// postsStore
import { create } from 'zustand';

import { getItem, removeItem, setItem } from '../storage/persist';
import { CommunityPost } from '../types/app';

const LEGACY_STORAGE_KEY = 'wildnote.user_posts_v1';

function storageKeyForUser(userId: string | null): string {
  return userId ? `${LEGACY_STORAGE_KEY}.${userId}` : LEGACY_STORAGE_KEY;
}

interface PostsState {
  currentUserId: string | null;
  userPosts: CommunityPost[];
  syncUserPosts: (userId: string | null) => Promise<void>;
  clearUserPosts: () => void;
  addPost: (post: CommunityPost) => void;
  updatePost: (id: string, patch: Partial<CommunityPost>) => void;
  removePost: (id: string) => void;
}

export const usePostsStore = create<PostsState>((set, get) => ({
  currentUserId: null,
  userPosts: [],
  syncUserPosts: async (userId) => {
    // Remove legacy global key so deleted/recreated accounts never inherit old posts
    removeItem(LEGACY_STORAGE_KEY).catch(() => {});
    if (!userId) {
      set({ currentUserId: null, userPosts: [] });
      return;
    }
    set({ currentUserId: userId, userPosts: [] });
    try {
      const raw = await getItem(storageKeyForUser(userId));
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        set({ userPosts: parsed });
      }
    } catch {
      set({ userPosts: [] });
    }
  },
  clearUserPosts: () => {
    set({ currentUserId: null, userPosts: [] });
  },
  addPost: (post) =>
    set((s) => {
      const next = [post, ...s.userPosts.filter((p) => p.id !== post.id)];
      if (s.currentUserId) {
        setItem(storageKeyForUser(s.currentUserId), JSON.stringify(next)).catch(() => {});
      }
      return { userPosts: next };
    }),
  updatePost: (id, patch) =>
    set((s) => {
      const next = s.userPosts.map((p) => (p.id === id ? { ...p, ...patch } : p));
      if (s.currentUserId) {
        setItem(storageKeyForUser(s.currentUserId), JSON.stringify(next)).catch(() => {});
      }
      return { userPosts: next };
    }),
  removePost: (id) =>
    set((s) => {
      const next = s.userPosts.filter((p) => p.id !== id);
      if (s.currentUserId) {
        setItem(storageKeyForUser(s.currentUserId), JSON.stringify(next)).catch(() => {});
      }
      return { userPosts: next };
    }),
}));
