// citizenStore — state dùng chung cho các màn citizen (mock, không đụng authStore)
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import { create } from 'zustand';

import {
  ChatMessage,
  CitizenProfile,
  JournalEntry,
  Observation,
  PlantGroup,
  Submission,
} from '../types/app';
import {
  seedJournal,
  seedObservations,
  seedProfile,
  seedSubmissions,
  speciesImages,
} from '../api/mock/mockData';
import { formatObservationDate } from '../utils/dates';

const PROFILE_KEY = 'wildnote.profile';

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

type ProfilePatch = Partial<Pick<CitizenProfile, 'name' | 'phone' | 'location' | 'avatarUri'>>;

function persistProfile(profile: CitizenProfile): void {
  const payload: ProfilePatch = {
    name: profile.name,
    phone: profile.phone,
    location: profile.location,
    avatarUri: profile.avatarUri,
  };
  setItem(PROFILE_KEY, JSON.stringify(payload)).catch(() => {});
}

interface CitizenState {
  profile: CitizenProfile;
  permissionsAsked: boolean;
  focus: 'plants' | 'animals';
  journal: JournalEntry[];
  observations: Observation[];
  submissions: Submission[];
  likedPosts: Record<string, boolean>;
  joinedChallenges: Record<string, boolean>;
  savedEvents: Record<string, boolean>;
  savedSpecies: Record<string, boolean>;
  chat: ChatMessage[];
  scanPlantType: PlantGroup;
  pendingScan: { image: number; plantType: PlantGroup } | null;
  /** URI ảnh thật người dùng chọn từ thư viện (upload flow) */
  pickedPhotoUri: string | null;

  setPermissionsAsked: (v: boolean) => void;
  setFocus: (v: 'plants' | 'animals') => void;
  setScanPlantType: (v: PlantGroup) => void;
  setPendingScan: (v: CitizenState['pendingScan']) => void;
  setPickedPhotoUri: (v: string | null) => void;
  /** Cập nhật hồ sơ (name/phone/location/avatarUri) + persist qua restart */
  updateProfile: (patch: ProfilePatch) => void;
  /** Nạp hồ sơ đã lưu từ SecureStore (gọi lúc boot) */
  hydrateProfile: () => Promise<void>;
  addXp: (amount: number) => void;
  addObservation: (obs: Observation) => void;
  addJournalEntry: (entry: JournalEntry) => void;
  removeJournalEntry: (id: string) => void;
  addSubmission: (sub: Submission) => void;
  toggleLike: (postId: string) => void;
  toggleJoinChallenge: (id: string) => void;
  toggleSaveEvent: (id: string) => void;
  toggleSaveSpecies: (id: string) => void;
  pushChat: (msg: ChatMessage) => void;
}

export const useCitizenStore = create<CitizenState>((set) => ({
  profile: seedProfile,
  permissionsAsked: false,
  focus: 'plants',
  journal: seedJournal,
  observations: seedObservations,
  submissions: seedSubmissions,
  likedPosts: {},
  joinedChallenges: {},
  savedEvents: {},
  savedSpecies: {},
  chat: [
    {
      id: 'bot-intro',
      role: 'bot',
      text: "Hello, I'm your chatbot assistance. Can I help you something?",
      time: 'Now',
    },
  ],
  scanPlantType: 'flowers',
  pendingScan: null,
  pickedPhotoUri: null,

  setPermissionsAsked: (v) => set({ permissionsAsked: v }),
  setFocus: (v) => set({ focus: v }),
  setScanPlantType: (v) => set({ scanPlantType: v }),
  setPendingScan: (v) => set({ pendingScan: v }),
  setPickedPhotoUri: (v) => set({ pickedPhotoUri: v }),
  updateProfile: (patch) =>
    set((s) => {
      const profile = { ...s.profile, ...patch };
      persistProfile(profile);
      return { profile };
    }),
  hydrateProfile: async () => {
    const raw = await getItem(PROFILE_KEY);
    if (!raw) return;
    try {
      const saved = JSON.parse(raw) as ProfilePatch;
      set((s) => ({ profile: { ...s.profile, ...saved } }));
    } catch {
      // bỏ qua dữ liệu hỏng
    }
  },
  addXp: (amount) =>
    set((s) => {
      let xp = s.profile.xp + amount;
      let level = s.profile.level;
      let xpMax = s.profile.xpMax;
      while (xp >= xpMax) {
        xp -= xpMax;
        level += 1;
        xpMax += 150;
      }
      return { profile: { ...s.profile, xp, level, xpMax } };
    }),
  addObservation: (obs) => set((s) => ({ observations: [obs, ...s.observations] })),
  addJournalEntry: (entry) => set((s) => ({ journal: [entry, ...s.journal] })),
  removeJournalEntry: (id) =>
    set((s) => ({ journal: s.journal.filter((j) => j.id !== id) })),
  addSubmission: (sub) => set((s) => ({ submissions: [sub, ...s.submissions] })),
  toggleLike: (postId) =>
    set((s) => ({
      likedPosts: { ...s.likedPosts, [postId]: !s.likedPosts[postId] },
    })),
  toggleJoinChallenge: (id) =>
    set((s) => ({
      joinedChallenges: { ...s.joinedChallenges, [id]: !s.joinedChallenges[id] },
    })),
  toggleSaveEvent: (id) =>
    set((s) => ({ savedEvents: { ...s.savedEvents, [id]: !s.savedEvents[id] } })),
  toggleSaveSpecies: (id) =>
    set((s) => ({
      savedSpecies: { ...s.savedSpecies, [id]: !s.savedSpecies[id] },
    })),
  pushChat: (msg) => set((s) => ({ chat: [...s.chat, msg] })),
}));

export function makeScanObservation(
  speciesId: string,
  status: Observation['status'],
): Observation {
  return {
    id: `obs-${Date.now()}`,
    speciesId,
    date: formatObservationDate(new Date()),
    location: 'Tao Dan Park, District 1',
    status,
    image: speciesImages.lotus,
  };
}
