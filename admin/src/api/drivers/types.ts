import type {
  AdminAuditEntry,
  AdminUser,
  ApiHealth,
  AuthSession,
  Challenge,
  ContentReport,
  DashboardData,
  GameEvent,
  LeaderboardEntry,
  ListSpeciesParams,
  ListSpeciesResult,
  ListUsersParams,
  ListUsersResult,
  ModerationItem,
  ModerationStatus,
  ReportStatus,
  RoleCode,
  RoleSummary,
  ScanFeedback,
  Species,
  SpeciesInput,
  SpeciesMedia,
  SupportTicket,
  SupportTicketDetail,
  SupportTicketStatus,
} from '../../types';

export interface UserUpdatePatch {
  displayName?: string;
  avatarUrl?: string;
}

export interface AdminDriver {
  login(username: string, password: string): Promise<AuthSession>;
  forgotPassword(email: string): Promise<void>;
  verifyResetOtp(email: string, otp: string): Promise<string>;
  resetPassword(resetToken: string, newPassword: string): Promise<void>;
  refreshSession(refreshToken: string): Promise<AuthSession['tokens']>;
  logout(refreshToken: string): Promise<void>;
  getDashboard(): Promise<DashboardData>;
  getAdminAudit(): Promise<AdminAuditEntry[]>;
  getApiHealth(): Promise<ApiHealth>;

  listUsers(params: ListUsersParams): Promise<ListUsersResult>;
  getUser(id: string): Promise<AdminUser>;
  createUser(input: {
    username: string;
    displayName: string;
    email: string;
    password: string;
    role: 'SCIENCE_MOD' | 'COMMUNITY_MGR';
  }): Promise<AdminUser>;
  updateUser(id: string, patch: UserUpdatePatch): Promise<AdminUser>;
  setUserRole(id: string, role: Exclude<RoleCode, 'SUPER_ADMIN'>): Promise<AdminUser>;
  deactivateUser(id: string): Promise<void>;
  activateUser(id: string): Promise<void>;
  deleteUser(id: string): Promise<void>;
  getMyPermissionCodes(): Promise<string[]>;

  listRoles(): Promise<RoleSummary[]>;
  listPermissionCatalog(): Promise<string[]>;
  updateRolePermissions(id: string, permissions: string[]): Promise<RoleSummary>;

  listChallenges(): Promise<Challenge[]>;
  createChallenge(input: Omit<Challenge, 'id' | 'participants'>): Promise<Challenge>;
  listEvents(): Promise<GameEvent[]>;
  createEvent(input: Omit<GameEvent, 'id' | 'participants'>): Promise<GameEvent>;
  listLeaderboard(): Promise<LeaderboardEntry[]>;

  listModeration(permissionCodes?: string[]): Promise<ModerationItem[]>;
  setModerationStatus(
    item: ModerationItem,
    status: ModerationStatus,
    reason?: string | null,
  ): Promise<ModerationItem>;

  listReports(status: ReportStatus): Promise<ContentReport[]>;
  reviewReport(
    id: string,
    status: Exclude<ReportStatus, 'open'>,
    resolution?: string | null,
  ): Promise<void>;

  listSupportTickets(): Promise<SupportTicket[]>;
  getSupportTicket(id: string): Promise<SupportTicketDetail>;
  replySupportTicket(id: string, body: string, status?: SupportTicketStatus): Promise<void>;
  updateSupportTicketStatus(id: string, status: SupportTicketStatus): Promise<void>;

  listSpecies(params: ListSpeciesParams): Promise<ListSpeciesResult>;
  getSpecies(id: string): Promise<Species>;
  createSpecies(input: SpeciesInput): Promise<Species>;
  updateSpecies(id: string, input: Omit<SpeciesInput, 'speciesKey'>): Promise<Species>;
  deleteSpecies(id: string): Promise<void>;
  uploadSpeciesImage(
    id: string,
    file: File,
    metadata: Pick<SpeciesMedia, 'altText' | 'photographer' | 'licenseName'>,
  ): Promise<SpeciesMedia>;
  deleteSpeciesImage(id: string, mediaId: string): Promise<void>;
  listScanReports(): Promise<{ items: ScanFeedback[]; total: number }>;

}
