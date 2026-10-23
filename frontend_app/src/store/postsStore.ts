// postsStore
import { create } from 'zustand';

import { CommunityPost } from '../types/app';

interface PostsState {
  userPosts: CommunityPost[];
  addPost: (post: CommunityPost) => void;
  updatePost: (id: string, patch: Partial<CommunityPost>) => void;
  removePost: (id: string) => void;
}

export const usePostsStore = create<PostsState>((set) => ({
  userPosts: [],
  addPost: (post) => set((s) => ({ userPosts: [post, ...s.userPosts] })),
  updatePost: (id, patch) =>
    set((s) => ({
      userPosts: s.userPosts.map((p) => (p.id === id ? { ...p, ...patch } : p)),
    })),
  removePost: (id) =>
    set((s) => ({ userPosts: s.userPosts.filter((p) => p.id !== id) })),
}));
