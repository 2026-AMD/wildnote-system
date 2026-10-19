// Mock API — Promise + delay để màn hình có trạng thái loading thật
import {
  ChatMessage,
  CommunityPost,
  EventItem,
  Challenge,
  LeaderboardUser,
  NotificationItem,
  Species,
} from '../../types/app';
import {
  challenges,
  communityFeed,
  events,
  getSpeciesById,
  leaderboard,
  notifications,
  speciesCatalog,
} from './mockData';

// Đặt EXPO_PUBLIC_FAIL_MOCK=1 trong .env → mọi mock API reject,
// dùng để test error UI (ErrorState/Retry) trên máy. Mặc định: không đổi hành vi.
const FORCE_FAIL = process.env.EXPO_PUBLIC_FAIL_MOCK === '1';

const delay = async (ms: number) => {
  await new Promise<void>((r) => setTimeout(r, ms));
  if (FORCE_FAIL) throw new Error('MOCK_FAIL');
};

export async function fetchSpeciesList(): Promise<Species[]> {
  await delay(350);
  return speciesCatalog;
}

export async function fetchLeaderboard(): Promise<LeaderboardUser[]> {
  await delay(400);
  return leaderboard;
}

export async function fetchCommunityFeed(): Promise<CommunityPost[]> {
  await delay(400);
  return communityFeed;
}

export async function fetchEvents(): Promise<EventItem[]> {
  await delay(400);
  return events;
}

export async function fetchChallenges(): Promise<Challenge[]> {
  await delay(400);
  return challenges;
}

export async function fetchNotifications(): Promise<NotificationItem[]> {
  await delay(300);
  return notifications;
}

export interface IdentificationResult {
  species: Species;
  confidence: number;
}

export async function identifySpecies(): Promise<IdentificationResult> {
  await delay(2200);
  return { species: getSpeciesById('lotus'), confidence: 95 };
}

const botReplies: { match: string[]; reply: string }[] = [
  {
    match: ['lotus', 'flower'],
    reply:
      'Lotus (Nelumbo nucifera) loves sunny ponds. Look near still water in parks like Tao Dan Park!',
  },
  {
    match: ['orchid'],
    reply:
      'Wild orchids often grow on tree trunks in humid forests. Try the shaded trails for a better chance.',
  },
  {
    match: ['challenge', 'challenge'],
    reply:
      'You are 2/3 through the Natural Challenge — one more plant species today to earn 350 XP!',
  },
  {
    match: ['xp', 'level', 'badge'],
    reply: 'You are Level 2 with 150/500 XP. Scan species to earn more XP and unlock badges!',
  },
  {
    match: ['hello', 'hi', 'help'],
    reply: 'Hi there! Ask me about plants, challenges, or tips for better identification.',
  },
];

export async function sendChatMessage(text: string): Promise<ChatMessage> {
  await delay(700);
  const lower = text.toLowerCase();
  const found = botReplies.find((r) => r.match.some((m) => lower.includes(m)));
  return {
    id: `bot-${Date.now()}`,
    role: 'bot',
    text:
      found?.reply ??
      'I am not sure about that yet, but try scanning the plant — I can help you identify it!',
    time: 'Now',
  };
}
