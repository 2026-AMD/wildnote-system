// Client API; live services are used by default and mock data is opt-in for local demos.
import { API_BASE } from '../base';
import { createApiClient } from '../client';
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
  classifySpeciesGroup,
  communityFeed,
  events,
  getSpeciesById,
  leaderboard,
  notifications,
  speciesCatalog,
  speciesImages,
} from './mockData';

const client = createApiClient(API_BASE);

const isLive = process.env.EXPO_PUBLIC_USE_MOCK !== '1';
const FORCE_FAIL = process.env.EXPO_PUBLIC_FAIL_MOCK === '1';

const delay = async (ms: number) => {
  await new Promise<void>((r) => setTimeout(r, ms));
  if (FORCE_FAIL) throw new Error('MOCK_FAIL');
};

/**
 * Luôn ưu tiên ảnh admin upload trong Species Catalog — backend trả
 * `image_url` dạng path tương đối tới gateway, cần nối API_BASE lên trước.
 * Ảnh bundled chỉ là fallback trang trí cho loài chưa có ảnh lưu trong DB.
 */
function imageSource(imageUrl: unknown, fallback: Species['image']): Species['image'] {
  if (typeof imageUrl !== 'string' || !imageUrl) return fallback;
  if (/^https?:\/\//.test(imageUrl)) return {uri: imageUrl};
  return {uri: `${API_BASE}${imageUrl}`};
}

type SpeciesRecord = {
  species_key: string;
  common_name: string;
  scientific_name?: string | null;
  color_hex?: string | null;
  description?: string | null;
  color_description?: string | null;
  habitat_description?: string | null;
  distribution_description?: string | null;
  warning_text?: string | null;
  image_url?: string | null;
};

/** Chuyển 1 record thô từ /species về Species của app (dùng chung cho trang & danh sách đầy đủ). */
function mapSpeciesRecord(item: SpeciesRecord): Species {
  const local = getSpeciesById(item.species_key);
  const group = classifySpeciesGroup(
    item.species_key,
    item.common_name || local.common || '',
    item.description || local.overview || '',
  );
  const isAnimal = group === 'animals';
  return {
    id: item.species_key,
    common: item.common_name || local.common || item.species_key,
    scientific: item.scientific_name || local.scientific || '',
    group,
    image: imageSource(item.image_url, local.image),
    overview: item.description || local.overview || item.common_name,
    habitat: item.habitat_description?.trim() || undefined,
    quickFacts: item.color_description || local.quickFacts,
    tags: isAnimal ? ['Animal', 'Wildlife', 'Vietnam'] : [group.charAt(0).toUpperCase() + group.slice(1), 'Wildlife', 'Vietnam'],
    colorSwatches: item.color_hex ? [item.color_hex] : [],
    warning: item.warning_text || local.warning,
    locationText: item.distribution_description || local.locationText || 'Vietnam',
  };
}

/**
 * Tải 1 trang loài (phân trang thật phía server) cho màn Explore:
 * `hasMore` cho biết còn trang kế tiếp hay không (items.length < limit => hết).
 */
export async function fetchSpeciesPage(
  limit: number,
  offset: number,
): Promise<{ items: Species[]; hasMore: boolean }> {
  if (isLive) {
    const res = await client.get<{ items: SpeciesRecord[] }>(
      `/species?limit=${limit}&offset=${offset}`,
    );
    if (!Array.isArray(res.data?.items)) {
      throw new Error('Species service returned an invalid catalogue response.');
    }
    return {
      items: res.data.items.map(mapSpeciesRecord),
      hasMore: res.data.items.length >= limit,
    };
  }
  await delay(350);
  return {
    items: speciesCatalog.slice(offset, offset + limit),
    hasMore: offset + limit < speciesCatalog.length,
  };
}

export async function fetchSpeciesList(): Promise<Species[]> {
  if (isLive) {
    const records: SpeciesRecord[] = [];
    const pageSize = 200;
    for (let offset = 0; ; offset += pageSize) {
      const res = await client.get<{ items: SpeciesRecord[] }>(
        `/species?limit=${pageSize}&offset=${offset}`,
      );
      if (!Array.isArray(res.data?.items)) {
        throw new Error('Species service returned an invalid catalogue response.');
      }
      records.push(...res.data.items);
      if (res.data.items.length < pageSize) break;
    }
    return records.map(mapSpeciesRecord);
  }
  await delay(350);
  return speciesCatalog;
}

export async function fetchSpeciesDetail(speciesKey: string): Promise<Species> {
  const local = getSpeciesById(speciesKey);
  if (isLive) {
    const res = await client.get<{
      common_name?: string | null;
      scientific_name?: string | null;
      color_hex?: string | null;
      image_url?: string | null;
      media?: Array<{ alt_text?: string | null; photographer?: string | null; license_name?: string | null }>;
      description?: string | null;
      wikipedia_summary?: string | null;
      color_description?: string | null;
      warning_text?: string | null;
      distribution_description?: string | null;
      habitat_description?: string | null;
    }>(`/species/${encodeURIComponent(speciesKey)}/details`);
    const details = res.data;
    if (!details) {
      throw new Error('Species service returned an empty detail response.');
    }
    const group = classifySpeciesGroup(
      speciesKey,
      details.common_name || local.common || '',
      details.description || details.wikipedia_summary || local.overview || '',
    );
    const isAnimal = group === 'animals';
    return {
      id: speciesKey,
      common: details.common_name || local.common,
      scientific: details.scientific_name || local.scientific || '',
      group,
      image: imageSource(details.image_url, local.image),
      imageCredit: details.media?.[0]
        ? [details.media[0].photographer, details.media[0].license_name].filter(Boolean).join(' · ')
        : undefined,
      imageSourceUrl: details.media?.[0]?.alt_text?.split(' — Source: ')[1],
      overview: details.description || details.wikipedia_summary || local.overview,
      habitat: details.habitat_description?.trim() || undefined,
      quickFacts: details.color_description || local.quickFacts,
      tags: isAnimal ? ['Animal', 'Wildlife', 'Vietnam'] : (local.tags || ['wildlife']),
      colorSwatches: details.color_hex ? [details.color_hex] : [],
      warning: details.warning_text || local.warning,
      locationText: details.distribution_description || local.locationText,
    };
  }
  return local;
}

export async function fetchLeaderboard(): Promise<LeaderboardUser[]> {
  if (isLive) {
    try {
      const res = await client.get<{ items: Array<{ user_id: string; display_name: string; total_xp: number; rank: number }> }>('/leaderboard?limit=20');
      if (res.data?.items && res.data.items.length > 0) {
        return res.data.items.map((item) => ({
          id: item.user_id,
          name: item.display_name || 'Citizen',
          initials: (item.display_name || 'C')
            .split(' ')
            .map((p) => p[0])
            .join('')
            .slice(0, 2)
            .toUpperCase(),
          xp: item.total_xp || 0,
        }));
      }
    } catch (err) {
      console.warn('Live /leaderboard fetch failed, using fallback:', err);
    }
  }
  await delay(400);
  return leaderboard;
}

function resolvePostImageUrl(rawUrl?: string | null): string | null {
  if (!rawUrl) return null;
  if (/^https?:\/\//i.test(rawUrl) || rawUrl.startsWith('data:')) return rawUrl;
  return `${API_BASE}${rawUrl.startsWith('/') ? '' : '/'}${rawUrl}`;
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  let result = '';
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i]!;
    const b1 = i + 1 < bytes.length ? bytes[i + 1]! : 0;
    const b2 = i + 2 < bytes.length ? bytes[i + 2]! : 0;
    result += chars[b0 >> 2];
    result += chars[((b0 & 3) << 4) | (b1 >> 4)];
    result += i + 1 < bytes.length ? chars[((b1 & 15) << 2) | (b2 >> 6)] : '=';
    result += i + 2 < bytes.length ? chars[b2 & 63] : '=';
  }
  return result;
}

export async function imageUriToBase64(imageUri: string): Promise<string> {
  if (imageUri.startsWith('data:')) {
    return imageUri;
  }
  const response = await fetch(imageUri);
  if (!response.ok) {
    throw new Error('Could not read the selected image.');
  }
  const blob = await response.blob();
  const buffer = await blob.arrayBuffer();
  return arrayBufferToBase64(buffer);
}

export async function fetchCommunityFeed(): Promise<CommunityPost[]> {
  if (isLive) {
    try {
      const res = await client.get<{ items: Array<{
        id: string;
        body?: string;
        status?: string;
        authorDisplayName?: string;
        imageUrl?: string | null;
        reactionCount?: number;
        commentCount?: number;
      }> }>('/posts?limit=50');
      return (res.data?.items ?? []).map((p) => {
        const resolvedImg = resolvePostImageUrl(p.imageUrl);
        return {
          id: String(p.id),
          author: p.authorDisplayName || 'Citizen',
          initials: (p.authorDisplayName || 'C').slice(0, 2).toUpperCase(),
          timeAgo: 'Recent',
          text: p.body || '',
          image: resolvedImg ? { uri: resolvedImg } : undefined,
          likes: p.reactionCount || 0,
          comments: p.commentCount || 0,
          moderationStatus: p.status === 'pending' ? 'pending' : 'active',
        };
      });
    } catch (err) {
      throw new Error(`Could not load community posts: ${err instanceof Error ? err.message : 'server request failed'}`);
    }
  }
  await delay(400);
  return communityFeed;
}

export interface CommunityCommentRecord {
  id: string;
  postId: string;
  authorUserId?: string | null;
  authorDisplayName?: string | null;
  body: string;
  status: string;
  moderationReason?: string | null;
  createdAt?: string;
}

export async function fetchPostCommentsApi(postId: string): Promise<CommunityCommentRecord[] | null> {
  if (!isLive || !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(postId)) return null;
  try {
    const res = await client.get<{ items: CommunityCommentRecord[] }>(
      `/posts/${encodeURIComponent(postId)}/comments?limit=100`,
    );
    return Array.isArray(res.data?.items) ? res.data.items : [];
  } catch (err) {
    console.warn('Live fetchPostCommentsApi failed:', err);
    return null;
  }
}

export async function createPostCommentApi(
  postId: string,
  body: string,
): Promise<CommunityCommentRecord | null> {
  if (!isLive || !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(postId)) return null;
  try {
    const res = await client.post<CommunityCommentRecord>(
      `/posts/${encodeURIComponent(postId)}/comments`,
      { body: body.trim() },
    );
    return res.data;
  } catch (err) {
    console.warn('Live createPostCommentApi failed:', err);
    return null;
  }
}

export async function updatePostCommentApi(
  postId: string,
  commentId: string,
  body: string,
): Promise<CommunityCommentRecord | null> {
  if (!isLive || !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(postId)) return null;
  try {
    const res = await client.patch<CommunityCommentRecord>(
      `/posts/${encodeURIComponent(postId)}/comments/${encodeURIComponent(commentId)}`,
      { body: body.trim() },
    );
    return res.data;
  } catch (err) {
    console.warn('Live updatePostCommentApi failed:', err);
    return null;
  }
}

export async function deletePostCommentApi(
  postId: string,
  commentId: string,
): Promise<boolean> {
  if (!isLive || !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(postId)) return false;
  try {
    await client.delete(
      `/posts/${encodeURIComponent(postId)}/comments/${encodeURIComponent(commentId)}`,
    );
    return true;
  } catch (err) {
    console.warn('Live deletePostCommentApi failed:', err);
    return false;
  }
}

export async function submitCommunityPost(
  body: string,
  imageUri?: string,
): Promise<{ id: string; imageUrl: string | null; imageError: string | null }> {
  if (!isLive) {
    await delay(400);
    return { id: `post-${Date.now()}`, imageUrl: imageUri ?? null, imageError: null };
  }

  let imageBase64: string | undefined;
  let prepareError: string | null = null;
  if (imageUri) {
    try {
      imageBase64 = await imageUriToBase64(imageUri);
    } catch (err) {
      prepareError = err instanceof Error ? err.message : 'Could not read image';
    }
  }

  const { data } = await client.post<{
    id: string;
    status: string;
    imageUrl?: string | null;
  }>('/posts', {
    body: body.trim(),
    visibility: 'public',
    ...(imageBase64 ? { imageBase64 } : {}),
  });

  if (!imageUri) {
    return { id: String(data.id), imageUrl: null, imageError: null };
  }

  if (data.imageUrl) {
    return {
      id: String(data.id),
      imageUrl: resolvePostImageUrl(data.imageUrl),
      imageError: null,
    };
  }

  if (imageBase64) {
    try {
      const upload = await client.post<{ imageUrl: string }>(
        `/posts/${encodeURIComponent(data.id)}/media/base64`,
        { imageBase64 },
      );
      return {
        id: String(data.id),
        imageUrl: resolvePostImageUrl(upload.data.imageUrl),
        imageError: null,
      };
    } catch (error) {
      const reason = error instanceof Error ? error.message : 'server request failed';
      return {
        id: String(data.id),
        imageUrl: null,
        imageError: `Your post was sent for review, but its image could not be uploaded: ${reason}`,
      };
    }
  }

  return {
    id: String(data.id),
    imageUrl: null,
    imageError: `Your post was sent for review, but its image could not be uploaded: ${prepareError ?? 'unknown error'}`,
  };
}

export async function fetchEvents(): Promise<EventItem[]> {
  if (isLive) {
    try {
      const res = await client.get<{ items: Array<any> }>('/events?limit=50');
      if (res.data?.items && res.data.items.length > 0) {
        return res.data.items.map((e, index) => {
          let dateStr = 'Upcoming';
          if (e.starts_at) {
            try {
              dateStr = new Date(e.starts_at).toLocaleDateString();
            } catch {}
          } else if (e.start_time || e.date) {
            dateStr = e.start_time || e.date;
          }
          return {
            id: String(e.id),
            title: e.title || '',
            date: dateStr,
            location: e.location_label || e.location || 'Vietnam',
            image: index % 2 === 0 ? speciesImages.eventForest : speciesImages.eventBamboo,
            status: (e.status as any) || 'upcoming',
          };
        });
      }
    } catch (err) {
      console.warn('Live /events fetch failed, using fallback:', err);
    }
  }
  await delay(400);
  return events;
}

export async function fetchChallenges(): Promise<Challenge[]> {
  if (isLive) {
    try {
      const res = await client.get<{
        items: Array<{
          id: string;
          title: string;
          description?: string;
          subtitle?: string;
          reward_xp?: number;
          xp_reward?: number;
          xp?: number;
          target_species_key?: string;
          badge_code?: string;
          progress?: number;
          goal_count?: number;
          total?: number;
          status?: string;
          ends_at?: string;
        }>;
      }>('/challenges?limit=100');
      if (res.data?.items && res.data.items.length > 0) {
        return res.data.items.map((c) => {
          let period: 'ongoing' | 'upcoming' | 'past' | 'completed' = 'ongoing';
          if (c.status === 'draft') period = 'upcoming';
          else if (c.status === 'cancelled') period = 'past';
          else if (c.status === 'completed') period = 'completed';
          else period = 'ongoing';

          let daysLeft = '7 days';
          if (c.ends_at) {
            const diff = Math.ceil((new Date(c.ends_at).getTime() - Date.now()) / (1000 * 3600 * 24));
            daysLeft = diff > 0 ? `${diff} days` : 'Ended';
          }

          return {
            id: String(c.id),
            title: c.title || '',
            subtitle: c.description || c.subtitle || '',
            image: challenges[0]?.image,
            xp: c.reward_xp ?? c.xp_reward ?? c.xp ?? 50,
            progress: c.progress || 0,
            total: c.goal_count || c.total || 1,
            period,
            daysLeft,
            targetSpeciesKey: c.target_species_key || c.badge_code || null,
          };
        });
      }
    } catch (err) {
      console.warn('Live /challenges fetch failed, using fallback:', err);
    }
  }
  await delay(400);
  return challenges;
}

export async function fetchNotifications(): Promise<NotificationItem[]> {
  if (isLive) {
    const items: NotificationItem[] = [];
    try {
      const modRes = await client.get<{
        items: Array<{
          id: string;
          subjectType: 'comment' | 'post';
          body: string;
          moderationReason?: string | null;
          moderatedAt?: string;
        }>;
      }>('/posts/moderation-notifications/mine');
      for (const m of modRes.data?.items ?? []) {
        const label = m.subjectType === 'comment' ? 'comment' : 'post';
        const reason = m.moderationReason?.trim() || 'Violates community guidelines';
        items.push({
          id: `mod-notif-${m.id}`,
          kind: 'alert',
          icon: 'alert-triangle',
          title: `Your ${label} was hidden by a moderator`,
          subtitle: `"${m.body}" — Reason: ${reason}`,
          time: 'Moderator notice',
          unread: true,
        });
      }
    } catch {}
    try {
      const obsRes = await client.get<{ items: Array<{ id: string; species_key: string; common_name?: string; status: string; created_at?: string }> }>('/observations/mine?limit=5');
      for (const obs of obsRes.data?.items ?? []) {
        items.push({
          id: `obs-notif-${obs.id}`,
          kind: 'alert',
          icon: 'check-circle',
          title: `Observation ${obs.status === 'approved' ? 'Approved' : 'Recorded'}`,
          subtitle: `Your sighting of ${obs.common_name || obs.species_key} is ${obs.status || 'saved'}.`,
          time: 'Recent',
          unread: obs.status === 'approved',
        });
      }
    } catch {}
    try {
      const evtRes = await client.get<{ items: Array<{ id: string; title: string; location_label?: string }> }>('/events?limit=3');
      for (const evt of evtRes.data?.items ?? []) {
        items.push({
          id: `evt-notif-${evt.id}`,
          kind: 'system',
          icon: 'calendar',
          title: 'Upcoming Community Event',
          subtitle: `${evt.title} (${evt.location_label || 'Vietnam'})`,
          time: 'Upcoming',
          unread: false,
        });
      }
    } catch {}
    if (items.length > 0) return items;
  }
  await delay(300);
  return notifications;
}

export interface SpeciesProposalRecord {
  id: string;
  commonName: string;
  scientificName?: string | null;
  status: 'pending' | 'approved' | 'rejected';
  createdAt?: string;
  imageUrl?: string | null;
}

export async function fetchMySpeciesProposalsApi(): Promise<SpeciesProposalRecord[]> {
  if (!isLive) return [];
  try {
    const res = await client.get<{ items: SpeciesProposalRecord[] }>('/species-proposals/mine');
    return Array.isArray(res.data?.items) ? res.data.items : [];
  } catch (err) {
    console.warn('Live /species-proposals/mine failed:', err);
    return [];
  }
}

export async function submitSpeciesProposalApi(input: {
  speciesKey?: string;
  commonName: string;
  scientificName?: string;
  description?: string;
  distributionDescription?: string;
  imageBase64?: string;
}): Promise<{ id: string; status: string; createdAt?: string; imageUrl?: string } | null> {
  if (!isLive) return null;
  try {
    const res = await client.post<{ id: string; status: string; createdAt?: string; imageUrl?: string }>(
      '/species-proposals',
      input,
    );
    return res.data;
  } catch (err) {
    console.warn('Live /species-proposals failed:', err);
    return null;
  }
}

export async function createSupportTicketApi(input: {
  subject: string;
  message: string;
  category: 'bug' | 'account' | 'feature' | 'other';
}): Promise<{ id: string; status: string } | null> {
  if (!isLive) return null;
  try {
    const res = await client.post<{ id: string; status: string }>('/support', input);
    return res.data;
  } catch (err) {
    console.warn('Live /support ticket failed:', err);
    return null;
  }
}

export type ContentReportReason =
  | 'spam'
  | 'inappropriate_content'
  | 'harassment'
  | 'misinformation'
  | 'other';

export async function createContentReportApi(input: {
  subjectType: 'post' | 'comment';
  subjectId: string;
  reasonCode: ContentReportReason;
  details?: string | null;
}): Promise<{ id: string; status: string; createdAt?: string }> {
  const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
    input.subjectId,
  );
  if (!isLive || !isUuid) {
    return { id: `local-${Date.now()}`, status: 'open' };
  }
  const res = await client.post<{ id: string; status: string; createdAt?: string }>('/reports', {
    subjectType: input.subjectType,
    subjectId: input.subjectId,
    reasonCode: input.reasonCode,
    details: input.details?.trim() || null,
  });
  return res.data;
}

export interface ObservationApiRecord {
  id: string;
  user_id: string;
  species_key: string;
  common_name?: string | null;
  scientific_name?: string | null;
  distribution_description?: string | null;
  scan_id?: string | null;
  latitude: number;
  longitude: number;
  observed_at?: string | null;
  notes?: string | null;
  visibility?: string;
  status?: string;
  created_at?: string | null;
  image_url?: string | null;
}

export async function createObservationApi(input: {
  species_key: string;
  latitude: number;
  longitude: number;
  notes?: string;
  visibility?: 'public' | 'private' | 'followers';
  scan_id?: string | null;
  image_base64?: string | null;
}): Promise<{
  id: string;
  status: string;
  image_url?: string | null;
  created_at?: string;
  observed_at?: string;
} | null> {
  if (!isLive) return null;
  try {
    const res = await client.post<{
      id: string;
      status: string;
      image_url?: string | null;
      created_at?: string;
      observed_at?: string;
    }>('/observations', input);
    return res.data;
  } catch (err) {
    console.warn('Live /observations post failed:', err);
    return null;
  }
}

export async function fetchMyObservationsApi(): Promise<ObservationApiRecord[] | null> {
  if (!isLive) return null;
  try {
    const res = await client.get<{ items: ObservationApiRecord[] }>('/observations/mine?limit=100');
    return Array.isArray(res.data?.items) ? res.data.items : [];
  } catch (err) {
    console.warn('Live /observations/mine fetch failed:', err);
    return null;
  }
}

export async function updateObservationNotesApi(id: string, notes: string): Promise<boolean> {
  if (!isLive) return false;
  try {
    await client.patch(`/observations/${encodeURIComponent(id)}`, { notes });
    return true;
  } catch (err) {
    console.warn('Live /observations patch failed:', err);
    return false;
  }
}

export async function deleteObservationApi(id: string): Promise<boolean> {
  if (!isLive) return false;
  try {
    await client.delete(`/observations/${encodeURIComponent(id)}`);
    return true;
  } catch (err) {
    console.warn('Live /observations delete failed:', err);
    return false;
  }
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
