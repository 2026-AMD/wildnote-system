import { ImageSourcePropType } from 'react-native';

export type PlantGroup = 'trees' | 'flowers' | 'herbs' | 'other';

export type Habitat = 'forest' | 'wetland' | 'urban' | 'other';

export interface Species {
  id: string;
  common: string;
  scientific: string;
  group: PlantGroup;
  image: ImageSourcePropType;
  overview: string;
  quickFacts?: string;
  tags: string[];
  colorSwatches: string[];
  warning?: string;
  locationText: string;
}

export interface Highlight {
  speciesId: string;
  tagline: string;
}

export type ObservationStatus = 'success' | 'fail';

export interface Observation {
  id: string;
  speciesId: string;
  date: string;
  location: string;
  status: ObservationStatus;
  image: ImageSourcePropType;
}

export interface JournalEntry {
  id: string;
  speciesId?: string;
  speciesName?: string;
  date: string;
  createdAt?: string;
  location: string;
  notes: string;
  photos: ImageSourcePropType[];
}

export interface LeaderboardUser {
  id: string;
  name: string;
  initials: string;
  xp: number;
}

export interface CommunityPost {
  id: string;
  author: string;
  initials: string;
  timeAgo: string;
  text: string;
  image?: ImageSourcePropType;
  likes: number;
  comments: number;
  tag?: string;
  mine?: boolean;
  speciesId?: string;
  speciesName?: string;
  location?: string;
  shareToJournal?: boolean;
}

export interface EventItem {
  id: string;
  title: string;
  date: string;
  location: string;
  image: ImageSourcePropType;
  status: 'ongoing' | 'upcoming' | 'past';
}

export interface Challenge {
  id: string;
  title: string;
  subtitle: string;
  image: ImageSourcePropType;
  xp: number;
  progress: number;
  total: number;
  period: 'ongoing' | 'upcoming' | 'past' | 'completed';
  daysLeft?: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  subtitle: string;
  time: string;
  kind: 'alert' | 'system';
  unread: boolean;
  icon: string;
}

export interface Submission {
  id: string;
  name: string;
  image: ImageSourcePropType;
  submittedAt: string;
  status: 'pending' | 'approved' | 'rejected';
}

export interface Badge {
  id: string;
  name: string;
  icon: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'bot';
  text: string;
  time: string;
}

export interface CitizenProfile {
  name: string;
  title: string;
  email: string;
  phone?: string;
  location: string;
  avatar: ImageSourcePropType;
  avatarUri?: string | null;
  level: number;
  xp: number;
  xpMax: number;
  observations: number;
  speciesCount: number;
}

export interface SavedScan {
  speciesId: string;
  common: string;
  scientific: string;
  confidence: number;
  imageUri?: string | null;
  savedAt: string;
}

export interface HelpCategory {
  key: string;
  title: string;
  subtitle: string;
  icon: string;
  subjects: string[];
}
