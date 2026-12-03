// citizenStore
import { Platform } from 'react-native';
import { create } from 'zustand';

import {
  ChatMessage,
  CitizenProfile,
  JournalEntry,
  Observation,
  PlantGroup,
  IdentificationAnalysis,
  Submission,
} from '../types/app';
import { fetchMyObservationsApi } from '../api/mock/mockApi';
import {
  getSpeciesById,
  seedProfile,
  speciesImages,
} from '../api/mock/mockData';
import { getItem, removeItem, setItem } from '../storage/persist';
import { formatObservationDate } from '../utils/dates';
import { API_BASE } from '../api/base';
import { usePostsStore } from './postsStore';
import { useSavedItemsStore } from './savedItemsStore';

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function isEphemeralBlobSource(img: unknown): boolean {
  if (!img || typeof img !== 'object' || !('uri' in (img as Record<string, unknown>))) {
    return false;
  }
  const uri = (img as { uri?: unknown }).uri;
  return typeof uri === 'string' && uri.startsWith('blob:');
}

function resolveServerImageUrl(rawUrl?: string | null): string | null {
  if (!rawUrl) return null;
  if (/^https?:\/\//i.test(rawUrl) || rawUrl.startsWith('data:')) return rawUrl;
  return `${API_BASE}${rawUrl.startsWith('/') ? '' : '/'}${rawUrl}`;
}

function sanitizeJournalEntry(entry: JournalEntry): JournalEntry {
  const cleanPhotos = (entry.photos ?? []).filter((p) => !isEphemeralBlobSource(p));
  if (cleanPhotos.length > 0) {
    return { ...entry, photos: cleanPhotos };
  }
  const fallbackImg = entry.speciesId ? getSpeciesById(entry.speciesId).image : speciesImages.unknownplant;
  return { ...entry, photos: [fallbackImg] };
}

function sanitizeObservation(obs: Observation): Observation {
  if (!isEphemeralBlobSource(obs.image)) return obs;
  const fallbackImg = obs.speciesId ? getSpeciesById(obs.speciesId).image : speciesImages.unknownplant;
  return { ...obs, image: fallbackImg };
}

const PROFILE_KEY = 'wildnote.profile';
const FOCUS_KEY = 'wildnote.focus';
const JOURNAL_KEY = 'wildnote.journal';
const OBSERVATIONS_KEY = 'wildnote.observations';

const DEFAULT_CHAT: ChatMessage[] = [
  {
    id: 'bot-intro',
    role: 'bot',
    text: "Hello, I'm your chatbot assistance. Can I help you something?",
    time: 'Now',
  },
];

function freshProfile(): CitizenProfile {
  return {
    ...seedProfile,
    name: 'Explorer',
    email: '',
    phone: '',
    location: 'Ho Chi Minh City',
    avatarUri: undefined,
    xp: 0,
    xpMax: 100,
    level: 1,
  };
}

function userKey(base: string, userId: string | null): string {
  return userId ? `${base}.${userId}` : base;
}

type ProfilePatch = Partial<Pick<CitizenProfile, 'name' | 'email' | 'phone' | 'location' | 'avatarUri' | 'xp' | 'xpMax' | 'level'>>;

function persistProfile(userId: string | null, profile: CitizenProfile): void {
  if (!userId) return;
  const safeAvatarUri =
    Platform.OS !== 'web' &&
    profile.avatarUri &&
    (profile.avatarUri.startsWith('data:') || profile.avatarUri.length > 512)
      ? undefined
      : profile.avatarUri;
  const payload: ProfilePatch = {
    name: profile.name,
    email: profile.email,
    phone: profile.phone,
    location: profile.location,
    avatarUri: safeAvatarUri,
    xp: profile.xp,
    xpMax: profile.xpMax,
    level: profile.level,
  };
  setItem(userKey(PROFILE_KEY, userId), JSON.stringify(payload)).catch(() => {});
}

function imageSignature(img: unknown): string {
  if (!img) return '';
  if (typeof img === 'number' || typeof img === 'string') return String(img);
  if (typeof img === 'object' && 'uri' in (img as Record<string, unknown>)) {
    return String((img as { uri?: unknown }).uri ?? '');
  }
  try {
    return JSON.stringify(img);
  } catch {
    return '';
  }
}

function journalSignature(entry: JournalEntry): string {
  const sp = (entry.speciesId || entry.speciesName || '').toLowerCase().trim();
  const dt = (entry.date || '').trim();
  const ph = imageSignature(entry.photos?.[0]);
  return `${sp}|${dt}|${ph}`;
}

function dedupeJournal(entries: JournalEntry[]): JournalEntry[] {
  const seenIds = new Set<string>();
  const seenSigs = new Set<string>();
  const out: JournalEntry[] = [];
  for (const item of entries) {
    if (!item || typeof item !== 'object') continue;
    const sig = journalSignature(item);
    if (seenIds.has(item.id) || (sig !== '||' && seenSigs.has(sig))) {
      continue;
    }
    seenIds.add(item.id);
    if (sig !== '||') seenSigs.add(sig);
    out.push(item);
  }
  return out;
}

function observationSignature(obs: Observation): string {
  const sp = (obs.speciesId || '').toLowerCase().trim();
  const dt = (obs.date || '').trim();
  const ph = imageSignature(obs.image);
  return `${sp}|${dt}|${ph}`;
}

function dedupeObservations(items: Observation[]): Observation[] {
  const seenIds = new Set<string>();
  const seenSigs = new Set<string>();
  const out: Observation[] = [];
  for (const item of items) {
    if (!item || typeof item !== 'object') continue;
    const sig = observationSignature(item);
    if (seenIds.has(item.id) || (sig !== '||' && seenSigs.has(sig))) {
      continue;
    }
    seenIds.add(item.id);
    if (sig !== '||') seenSigs.add(sig);
    out.push(item);
  }
  return out;
}

function persistJournal(userId: string | null, journal: JournalEntry[]): void {
  if (!userId) return;
  setItem(userKey(JOURNAL_KEY, userId), JSON.stringify(journal)).catch(() => {});
}

function persistObservations(userId: string | null, obs: Observation[]): void {
  if (!userId) return;
  setItem(userKey(OBSERVATIONS_KEY, userId), JSON.stringify(obs)).catch(() => {});
}

export interface ActiveChallenge {
  id: string;
  title: string;
  targetSpeciesKey?: string | null;
  rewardXp: number;
}

interface CitizenState {
  currentUserId: string | null;
  profile: CitizenProfile;
  activeChallenge: ActiveChallenge | null;
  completedChallenges: Record<string, boolean>;
  lastCompletedChallenge: { title: string; xp: number } | null;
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
  chatConversationId: string | null;
  scanPlantType: PlantGroup;
  pendingScan: { image: number; plantType: PlantGroup } | null;
  pickedPhotoUri: string | null;
  pickedPhotoBase64: string | null;
  identification: IdentificationAnalysis | null;

  setPermissionsAsked: (v: boolean) => void;
  setFocus: (v: 'plants' | 'animals') => void;
  hydrateFocus: () => Promise<void>;
  setScanPlantType: (v: PlantGroup) => void;
  setPendingScan: (v: CitizenState['pendingScan']) => void;
  setPickedPhotoUri: (v: string | null) => void;
  setPickedPhotoBase64: (v: string | null) => void;
  setIdentification: (v: IdentificationAnalysis | null) => void;
  setChatConversationId: (v: string | null) => void;
  updateProfile: (patch: ProfilePatch) => void;
  syncWithUser: (user: { id?: string; displayName?: string; email?: string; avatarUrl?: string | null; phone?: string | null; location?: string | null } | null) => void;
  resetProfile: () => void;
  hydrateProfile: () => Promise<void>;
  hydrateJournal: () => Promise<void>;
  hydrateObservations: () => Promise<void>;
  addXp: (amount: number) => void;
  addObservation: (obs: Observation) => void;
  addJournalEntry: (entry: JournalEntry) => void;
  removeJournalEntry: (id: string) => void;
  addSubmission: (sub: Submission) => void;
  toggleLike: (postId: string) => void;
  toggleJoinChallenge: (id: string) => void;
  setActiveChallenge: (ch: ActiveChallenge | null) => void;
  markChallengeCompleted: (id: string, xpEarned: number) => void;
  setLastCompletedChallenge: (v: { title: string; xp: number } | null) => void;
  toggleSaveEvent: (id: string) => void;
  toggleSaveSpecies: (id: string) => void;
  pushChat: (msg: ChatMessage) => void;
}

export const useCitizenStore = create<CitizenState>((set, get) => ({
  currentUserId: null,
  profile: freshProfile(),
  permissionsAsked: false,
  focus: 'plants',
  journal: [],
  observations: [],
  submissions: [],
  likedPosts: {},
  joinedChallenges: {},
  activeChallenge: null,
  completedChallenges: {},
  lastCompletedChallenge: null,
  savedEvents: {},
  savedSpecies: {},
  chat: DEFAULT_CHAT,
  chatConversationId: null,
  scanPlantType: 'flowers',
  pendingScan: null,
  pickedPhotoUri: null,
  pickedPhotoBase64: null,
  identification: null,

  setPermissionsAsked: (v) => set({ permissionsAsked: v }),
  setFocus: (v) => {
    set({ focus: v });
    setItem(FOCUS_KEY, v).catch(() => {});
  },
  hydrateFocus: async () => {
    const raw = await getItem(FOCUS_KEY);
    if (raw === 'plants' || raw === 'animals') set({ focus: raw });
  },
  setScanPlantType: (v) => set({ scanPlantType: v }),
  setPendingScan: (v) => set({ pendingScan: v }),
  setPickedPhotoUri: (v) => set({ pickedPhotoUri: v }),
  setPickedPhotoBase64: (v) => set({ pickedPhotoBase64: v }),
  setIdentification: (v) => set({ identification: v }),
  setChatConversationId: (v) => set({ chatConversationId: v }),
  updateProfile: (patch) =>
    set((s) => {
      const profile = { ...s.profile, ...patch };
      persistProfile(s.currentUserId, profile);
      return { profile };
    }),
  syncWithUser: (user) => {
    // Purge legacy un-scoped keys so deleted/recreated accounts never see stale data
    removeItem(PROFILE_KEY).catch(() => {});
    removeItem(JOURNAL_KEY).catch(() => {});
    removeItem(OBSERVATIONS_KEY).catch(() => {});

    if (!user) return;
    const nextUserId = user.id ?? null;
    const prevUserId = get().currentUserId;
    const isDifferentUser = nextUserId !== prevUserId;

    set((s) => {
      const base = isDifferentUser ? freshProfile() : { ...s.profile };
      if (user.displayName && user.displayName.trim().length > 0) {
        base.name = user.displayName.trim();
      }
      if (user.email && user.email.trim().length > 0) {
        base.email = user.email.trim();
      }
      base.phone = user.phone?.trim() ?? '';
      base.location = user.location?.trim() || base.location;
      base.avatarUri = user.avatarUrl
        ? /^https?:\/\//i.test(user.avatarUrl) || user.avatarUrl.startsWith('data:')
          ? user.avatarUrl
          : `${API_BASE}${user.avatarUrl}`
        : undefined;
      persistProfile(nextUserId, base);
      if (isDifferentUser) {
        return {
          currentUserId: nextUserId,
          profile: base,
          journal: [],
          observations: [],
          submissions: [],
          likedPosts: {},
          joinedChallenges: {},
          savedEvents: {},
          savedSpecies: {},
          chat: DEFAULT_CHAT,
          chatConversationId: null,
        };
      }
      return { profile: base };
    });

    if (isDifferentUser && nextUserId) {
      void get().hydrateProfile();
      void get().hydrateJournal();
      void get().hydrateObservations();
      void usePostsStore.getState().syncUserPosts(nextUserId);
      void useSavedItemsStore.getState().hydrate(nextUserId);
    }
  },
  resetProfile: () => {
    set({
      currentUserId: null,
      profile: freshProfile(),
      journal: [],
      observations: [],
      submissions: [],
      likedPosts: {},
      joinedChallenges: {},
      savedEvents: {},
      savedSpecies: {},
      chat: DEFAULT_CHAT,
      chatConversationId: null,
    });
    usePostsStore.getState().clearUserPosts();
    useSavedItemsStore.getState().clearSavedItems();
  },
  hydrateProfile: async () => {
    const uid = get().currentUserId;
    if (!uid) return;
    const raw = await getItem(userKey(PROFILE_KEY, uid));
    if (!raw) return;
    try {
      const saved = JSON.parse(raw) as ProfilePatch;
      set((s) => ({
        profile: {
          ...s.profile,
          xp: saved.xp ?? s.profile.xp,
          xpMax: saved.xpMax ?? s.profile.xpMax,
          level: saved.level ?? s.profile.level,
          phone: saved.phone ?? s.profile.phone,
          location: saved.location ?? s.profile.location,
        },
      }));
    } catch {
    }
  },
  hydrateJournal: async () => {
    const uid = get().currentUserId;
    if (!uid) {
      set({ journal: [] });
      return;
    }
    let localCleaned: JournalEntry[] = [];
    const raw = await getItem(userKey(JOURNAL_KEY, uid));
    if (raw) {
      try {
        const saved = JSON.parse(raw) as JournalEntry[];
        if (Array.isArray(saved)) {
          localCleaned = dedupeJournal(saved.map(sanitizeJournalEntry));
          set({ journal: localCleaned });
        }
      } catch {
        localCleaned = [];
      }
    } else {
      set({ journal: [] });
    }

    const remoteItems = await fetchMyObservationsApi();
    if (get().currentUserId !== uid) return;
    if (remoteItems !== null) {
      const remoteEntries: JournalEntry[] = remoteItems.map((item) => {
        const species = getSpeciesById(item.species_key);
        const resolvedUrl = resolveServerImageUrl(item.image_url);
        const photo = resolvedUrl ? ({ uri: resolvedUrl } as any) : species.image;
        const createdIso = item.observed_at || item.created_at || new Date().toISOString();
        return {
          id: item.id,
          speciesId: item.species_key,
          speciesName: item.common_name || species.common,
          date: formatObservationDate(new Date(createdIso)),
          createdAt: createdIso,
          location: item.distribution_description || species.locationText || 'Vietnam',
          notes: item.notes || '',
          photos: [photo],
        };
      });
      const localOnly = localCleaned.filter((item) => !UUID_RE.test(item.id));
      const merged = dedupeJournal([...remoteEntries, ...localOnly]);
      set({ journal: merged });
      persistJournal(uid, merged);
    } else if (raw) {
      persistJournal(uid, localCleaned);
    }
  },
  hydrateObservations: async () => {
    const uid = get().currentUserId;
    if (!uid) {
      set({ observations: [] });
      return;
    }
    let localCleaned: Observation[] = [];
    const raw = await getItem(userKey(OBSERVATIONS_KEY, uid));
    if (raw) {
      try {
        const saved = JSON.parse(raw) as Observation[];
        if (Array.isArray(saved)) {
          localCleaned = dedupeObservations(saved.map(sanitizeObservation));
          set({ observations: localCleaned });
        }
      } catch {
        localCleaned = [];
      }
    } else {
      set({ observations: [] });
    }

    const remoteItems = await fetchMyObservationsApi();
    if (get().currentUserId !== uid) return;
    if (remoteItems !== null) {
      const remoteObs: Observation[] = remoteItems.map((item) => {
        const species = getSpeciesById(item.species_key);
        const resolvedUrl = resolveServerImageUrl(item.image_url);
        const photo = resolvedUrl ? ({ uri: resolvedUrl } as any) : species.image;
        const createdIso = item.observed_at || item.created_at || new Date().toISOString();
        return {
          id: item.id,
          speciesId: item.species_key,
          date: formatObservationDate(new Date(createdIso)),
          location: item.distribution_description || species.locationText || 'Vietnam',
          status: item.status === 'rejected' ? 'fail' : 'success',
          image: photo,
        };
      });
      const localOnly = localCleaned.filter((item) => !UUID_RE.test(item.id));
      const merged = dedupeObservations([...remoteObs, ...localOnly]);
      set({ observations: merged });
      persistObservations(uid, merged);
    } else if (raw) {
      persistObservations(uid, localCleaned);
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
      const next = { ...s.profile, xp, level, xpMax };
      persistProfile(s.currentUserId, next);
      return { profile: next };
    }),
  addObservation: (obs) =>
    set((s) => {
      const observations = dedupeObservations([obs, ...s.observations]);
      persistObservations(s.currentUserId, observations);
      return { observations };
    }),
  addJournalEntry: (entry) =>
    set((s) => {
      const existsById = s.journal.some((j) => j.id === entry.id);
      const journal = existsById
        ? s.journal.map((j) => (j.id === entry.id ? entry : j))
        : dedupeJournal([entry, ...s.journal]);
      persistJournal(s.currentUserId, journal);
      return { journal };
    }),
  removeJournalEntry: (id) =>
    set((s) => {
      const journal = s.journal.filter((j) => j.id !== id);
      persistJournal(s.currentUserId, journal);
      return { journal };
    }),
  addSubmission: (sub) => set((s) => ({ submissions: [sub, ...s.submissions] })),
  toggleLike: (postId) =>
    set((s) => ({
      likedPosts: { ...s.likedPosts, [postId]: !s.likedPosts[postId] },
    })),
  toggleJoinChallenge: (id) =>
    set((s) => ({
      joinedChallenges: { ...s.joinedChallenges, [id]: !s.joinedChallenges[id] },
    })),
  setActiveChallenge: (ch) => set({ activeChallenge: ch }),
  markChallengeCompleted: (id, xpEarned) => {
    get().addXp(xpEarned);
    const ch = get().activeChallenge;
    set((s) => ({
      completedChallenges: { ...s.completedChallenges, [id]: true },
      activeChallenge: s.activeChallenge?.id === id ? null : s.activeChallenge,
      lastCompletedChallenge: ch?.id === id ? { title: ch.title, xp: xpEarned } : null,
    }));
  },
  setLastCompletedChallenge: (v) => set({ lastCompletedChallenge: v }),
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
