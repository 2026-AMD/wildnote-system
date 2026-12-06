// Shared domain types for the Wildnote admin web.

export type RoleCode = 'CITIZEN' | 'SCIENCE_MOD' | 'COMMUNITY_MGR' | 'SUPER_ADMIN';

export const ROLE_LABELS: Record<RoleCode, string> = {
  CITIZEN: 'Citizen',
  SCIENCE_MOD: 'Science Moderator',
  COMMUNITY_MGR: 'Community Manager',
  SUPER_ADMIN: 'Super Admin',
};

export type BadgeTone = 'brand' | 'ok' | 'neutral' | 'danger' | 'warn' | 'info';

export const ROLE_BADGE_TONE: Record<RoleCode, BadgeTone> = {
  CITIZEN: 'neutral',
  SCIENCE_MOD: 'info',
  COMMUNITY_MGR: 'info',
  SUPER_ADMIN: 'brand',
};

export interface SessionUser {
  id: string;
  email: string;
  displayName: string;
  role: RoleCode;
  emailVerified: boolean;
}

export interface TokenPair {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
}

export interface AuthSession {
  user: SessionUser;
  tokens: TokenPair;
}

export interface AdminUser {
  id: string;
  username?: string | null;
  email: string;
  displayName: string;
  avatarUrl?: string | null;
  role: RoleCode;
  emailVerified: boolean;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface ListUsersParams {
  q?: string;
  active?: boolean | null;
  role?: RoleCode | null;
  offset: number;
  limit: number;
}

export interface ListUsersResult {
  items: AdminUser[];
  total: number;
}

export type IucnStatus = 'LC' | 'NT' | 'VU' | 'EN' | 'CR' | 'EW' | 'EX' | 'Unknown';

export const IUCN_LABELS: Record<IucnStatus, string> = {
  LC: 'Least Concern',
  NT: 'Near Threatened',
  VU: 'Vulnerable',
  EN: 'Endangered',
  CR: 'Critically Endangered',
  EW: 'Extinct in the Wild',
  EX: 'Extinct',
  Unknown: 'Not assessed',
};

export const IUCN_TONE: Record<IucnStatus, BadgeTone> = {
  LC: 'ok',
  NT: 'neutral',
  VU: 'warn',
  EN: 'warn',
  CR: 'danger',
  EW: 'danger',
  EX: 'neutral',
  Unknown: 'neutral',
};

export interface Species {
  id: string;
  commonName: string;
  scientificName: string;
  localName?: string | null;
  colorDescription?: string | null;
  colorHex?: string | null;
  habitatDescription?: string | null;
  distributionDescription?: string | null;
  warningText?: string | null;
  description?: string | null;
  status: IucnStatus;
  observations: number;
  updatedAt: string;
  imageUrl: string | null;
  media?: SpeciesMedia[];
}

export interface SpeciesMedia {
  id: string;
  imageUrl: string;
  altText: string | null;
  photographer: string | null;
  licenseName: string | null;
  createdAt: string | null;
}

export interface SpeciesInput {
  speciesKey: string;
  commonName: string;
  scientificName: string | null;
  localName: string | null;
  colorDescription: string | null;
  colorHex: string | null;
  habitatDescription: string | null;
  distributionDescription: string | null;
  warningText: string | null;
  description: string | null;
  conservationStatus: IucnStatus | null;
}

export interface ListSpeciesParams {
  q?: string;
  threatened?: boolean;
  missingImages?: boolean;
  offset: number;
  limit: number;
}

export interface ListSpeciesResult {
  items: Species[];
  total: number;
}

export interface StatCardData {
  key: string;
  label: string;
  value: string;
  delta: string;
}

export interface NewUsersPoint {
  month: string;
  users: number;
}

export interface SpeciesSlice {
  name: string;
  value: number;
  color: string;
}

export interface ActivityRow {
  id: string;
  user: string;
  email: string;
  action: string;
  target: string;
  time: string;
  status: BadgeTone;
  statusLabel: string;
}

export interface DashboardData {
  stats: StatCardData[];
  newUsers: NewUsersPoint[];
  species: SpeciesSlice[];
  activity: ActivityRow[];
}

export interface AdminAuditEntry {
  id: string;
  actor: string;
  action: string;
  details: Record<string, unknown>;
  createdAt: string;
}

export interface RoleSummary {
  id: string;
  name: string;
  description: string;
  users: number;
  permissions: string[];
}

export type ChallengeStatus = 'draft' | 'active' | 'cancelled';

export interface Challenge {
  id: string;
  title: string;
  description: string | null;
  rewardXp: number;
  participants: number;
  startsAt: string;
  endsAt: string;
  status: ChallengeStatus;
  targetSpeciesKey?: string | null;
}

export interface GameEvent {
  id: string;
  title: string;
  description: string | null;
  startsAt: string;
  endsAt: string | null;
  locationLabel: string | null;
  participants: number;
  status: ChallengeStatus;
  targetSpeciesKey?: string | null;
}

export interface LeaderboardEntry {
  user_id: string;
  display_name: string;
  total_xp: number;
  rank: number;
}

export type ModerationStatus = 'pending' | 'approved' | 'rejected' | 'deleted';

export type ReportStatus = 'open' | 'in_review' | 'resolved' | 'dismissed';

export interface ContentReport {
  id: string;
  reporterUserId: string | null;
  subjectType: string;
  subjectId: string;
  reasonCode: string;
  details: string | null;
  status: ReportStatus;
  assignedTo: string | null;
  resolution: string | null;
  createdAt: string;
  updatedAt: string;
}

export type SupportTicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed';
export type SupportTicketCategory = 'bug' | 'account' | 'feature' | 'other';

export interface SupportTicket {
  id: string;
  userId: string | null;
  subject: string;
  category: SupportTicketCategory;
  status: SupportTicketStatus;
  assignedTo: string | null;
  createdAt: string;
  updatedAt: string;
  displayName: string | null;
  messageCount: number;
}

export interface SupportTicketMessage {
  id: string;
  authorUserId: string | null;
  isStaff: boolean;
  body: string;
  createdAt: string;
  displayName: string | null;
}

export interface SupportTicketDetail extends Omit<SupportTicket, 'messageCount'> {
  message: string;
  messages: SupportTicketMessage[];
}

export interface ModerationItem {
  id: string;
  contentType: 'observation' | 'post' | 'comment' | 'species_proposal';
  species: string;
  scientificName: string;
  thumbnail: string | null;
  location: string;
  confidence: number | null;
  uploaderRef: string;
  submittedAt: string;
  status: ModerationStatus;
  moderationReason?: string | null;
}

export type ScanReportStatus = 'open' | 'accepted' | 'dismissed';

export interface ScanFeedback {
  id: string;
  scanId: string;
  feedbackType: string;
  species: string;
  suggestedSpecies: string | null;
  confidence: number | null;
  reporterRef: string;
  comment: string | null;
  reportedAt: string;
}

export interface ApiHealth {
  status: string;
  service: string;
  services: Record<string, {
    up: boolean;
    detail: unknown;
  }>;
}
