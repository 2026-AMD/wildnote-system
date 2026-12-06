import { client, extractApiError } from '../../lib/api';
import type {
  AdminAuditEntry,
  AdminUser,
  ApiHealth,
  AuthSession,
  Challenge,
  ContentReport,
  DashboardData,
  GameEvent,
  IucnStatus,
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
} from '../../types';
import type { AdminDriver, UserUpdatePatch } from './types';

async function request<T>(fn: () => Promise<{ data: T }>): Promise<T> {
  try {
    const { data } = await fn();
    return data;
  } catch (error) {
    throw extractApiError(error);
  }
}

const roleToApi: Record<RoleCode, string> = {
  CITIZEN: 'customer',
  SCIENCE_MOD: 'science_moderator',
  COMMUNITY_MGR: 'community_manager',
  SUPER_ADMIN: 'super_admin',
};

// Backend status vocab differs per content type; map it onto the console's
// unified moderation vocabulary (observations already speak it natively).
const POST_STATUS_MAP: Record<'pending' | 'active' | 'hidden' | 'deleted', ModerationStatus> = {
  pending: 'pending',
  active: 'approved',
  hidden: 'rejected',
  deleted: 'deleted',
};

// Comments have no pending state (the queue only accepts active|hidden|deleted).
const COMMENT_STATUS_MAP: Record<'active' | 'hidden' | 'deleted', ModerationStatus> = {
  active: 'approved',
  hidden: 'rejected',
  deleted: 'deleted',
};

const validStatus = (value: string | null | undefined): IucnStatus => {
  switch (value?.toUpperCase()) {
    case 'LC':
    case 'NT':
    case 'VU':
    case 'EN':
    case 'CR':
    case 'EW':
    case 'EX':
      return value.toUpperCase() as IucnStatus;
    default:
      return 'Unknown';
  }
};

function withAbsoluteAvatarUrl(user: AdminUser): AdminUser {
  if (!user.avatarUrl || /^https?:\/\//i.test(user.avatarUrl) || user.avatarUrl.startsWith('data:')) return user;
  return {
    ...user,
    avatarUrl: new URL(user.avatarUrl, client.defaults.baseURL).toString(),
  };
}

export const liveDriver: AdminDriver = {
  login(username, password) {
    return request<AuthSession>(() =>
      client.post('/admin/auth/login', {
        username: username.trim().toLowerCase(),
        password,
      }),
    );
  },

  async forgotPassword(email) {
    await request(() => client.post('/auth/forgot-password', { email: email.trim().toLowerCase() }));
  },

  async verifyResetOtp(email, otp) {
    const result = await request<{ kind: string; resetToken: string }>(() =>
      client.post('/auth/verify-otp', { email: email.trim().toLowerCase(), otp, purpose: 'reset' }),
    );
    if (result.kind !== 'reset' || !result.resetToken) throw new Error('Invalid password reset session.');
    return result.resetToken;
  },

  async resetPassword(resetToken, newPassword) {
    await request(() => client.post('/auth/reset-password', { resetToken, newPassword }));
  },

  refreshSession(refreshToken) {
    return request<AuthSession['tokens']>(() =>
      client.post('/auth/refresh', { refreshToken }),
    );
  },

  async logout(refreshToken) {
    await request(() => client.post('/auth/logout', { refreshToken }));
  },

  getDashboard() {
    return request<DashboardData>(() => client.get('/admin/dashboard'));
  },

  async getAdminAudit() {
    const result = await request<{ items: {
      id: string;
      actor: string;
      action: string;
      details: Record<string, unknown>;
      createdAt: string;
    }[] }>(() => client.get('/admin/audit'));
    return result.items as AdminAuditEntry[];
  },

  getApiHealth() {
    return request<ApiHealth>(() => client.get('/health'));
  },

  async listUsers({ q, active, role, offset, limit }: ListUsersParams) {
    const result = await request<ListUsersResult>(() =>
      client.get('/admin/users', {
        params: {
          q: q?.trim() || undefined,
          active: active ?? undefined,
          roleCode: role ? roleToApi[role] : undefined,
          offset,
          limit,
        },
      }),
    );
    return { ...result, items: result.items.map(withAbsoluteAvatarUrl) };
  },

  async getUser(id) {
    const user = await request<AdminUser>(() =>
      client.get(`/admin/users/${encodeURIComponent(id)}`),
    );
    return withAbsoluteAvatarUrl(user);
  },

  async createUser({ username, displayName, email, password, role }) {
    const result = await request<{ userId: string }>(() =>
      client.post('/admin/users', {
        username: username.trim().toLowerCase(),
        displayName: displayName.trim(),
        email: email.trim().toLowerCase(),
        password,
        roleCode: roleToApi[role],
      }),
    );
    const user = await request<AdminUser>(() =>
      client.get(`/admin/users/${encodeURIComponent(result.userId)}`),
    );
    return withAbsoluteAvatarUrl(user);
  },

  async updateUser(id, patch: UserUpdatePatch) {
    const user = await request<AdminUser>(() =>
      client.patch(`/admin/users/${encodeURIComponent(id)}`, patch),
    );
    return withAbsoluteAvatarUrl(user);
  },

  async setUserRole(id, role) {
    const user = await request<AdminUser>(() =>
      client.put(`/admin/users/${encodeURIComponent(id)}/role`, {
        roleCode: roleToApi[role],
      }),
    );
    return withAbsoluteAvatarUrl(user);
  },

  async deactivateUser(id) {
    await request(() => client.post(`/admin/users/${encodeURIComponent(id)}/deactivate`));
  },

  async activateUser(id) {
    await request(() => client.post(`/admin/users/${encodeURIComponent(id)}/activate`));
  },

  async deleteUser(id) {
    await request(() => client.delete(`/admin/users/${encodeURIComponent(id)}`));
  },

  async getMyPermissionCodes() {
    const result = await request<{ permissionCodes: string[] }>(() =>
      client.get('/auth/me/permissions'),
    );
    return result.permissionCodes;
  },

  async listRoles() {
    const [roles, permissions] = await Promise.all([
      request<{ items: { code: string; name: string; description: string; users: number }[] }>(
        () => client.get('/admin/roles'),
      ),
      request<{ items: { code: string; roles: string[] }[] }>(() =>
        client.get('/admin/permissions'),
      ),
    ]);

    return roles.items.map((role): RoleSummary => ({
      id: role.code,
      name: role.name,
      description: role.description ?? '',
      users: role.users,
      permissions: permissions.items
        .filter((permission) => permission.roles.includes(role.code))
        .map((permission) => permission.code),
    }));
  },

  async listPermissionCatalog() {
    const result = await request<{ items: { code: string }[] }>(() =>
      client.get('/admin/permissions'),
    );
    return result.items.map((permission) => permission.code);
  },

  async updateRolePermissions(id, permissions) {
    await request(() =>
      client.put(`/admin/roles/${encodeURIComponent(id)}/permissions`, {
        permissionCodes: permissions,
      }),
    );
    const roles = await liveDriver.listRoles();
    const updated = roles.find((role) => role.id === id);
    if (!updated) throw new Error('Updated role was not returned by the server.');
    return updated;
  },

  async listChallenges() {
    const result = await request<{ items: Challenge[] }>(() =>
      client.get('/admin/community/challenges', { params: { limit: 200 } }),
    );
    return result.items;
  },

  createChallenge(input) {
    return request<Omit<Challenge, 'participants'>>(() =>
      client.post('/admin/community/challenges', {
        title: input.title,
        description: input.description,
        startsAt: input.startsAt,
        endsAt: input.endsAt,
        rewardXp: input.rewardXp,
        status: input.status,
        targetSpeciesKey: input.targetSpeciesKey || null,
      }),
    ).then((challenge) => ({ ...challenge, participants: 0 }));
  },

  async listEvents() {
    const result = await request<{ items: GameEvent[] }>(() =>
      client.get('/admin/community/events', { params: { limit: 200 } }),
    );
    return result.items;
  },

  createEvent(input) {
    return request<Omit<GameEvent, 'participants'>>(() =>
      client.post('/admin/community/events', {
        title: input.title,
        description: input.description,
        startsAt: input.startsAt,
        endsAt: input.endsAt,
        locationLabel: input.locationLabel,
        status: input.status,
        targetSpeciesKey: input.targetSpeciesKey || null,
      }),
    ).then((event) => ({ ...event, participants: 0 }));
  },

  async listLeaderboard() {
    const result = await request<{ items: LeaderboardEntry[] }>(() =>
      client.get('/leaderboard', { params: { limit: 20 } }),
    );
    return result.items;
  },

  async listModeration(permissionCodes) {
    permissionCodes ??= await liveDriver.getMyPermissionCodes();
    const requests: Promise<ModerationItem[]>[] = [];

    if (permissionCodes.includes('biodiversity.observations.review')) {
      requests.push(
        request<{ items: {
        id: string;
        userId: string;
        commonName: string | null;
        scientificName: string | null;
        latitude: number;
        longitude: number;
        matchScore: number | null;
        createdAt: string;
        status: ModerationStatus;
        imageUrl?: string | null;
        }[] }>(() => client.get('/admin/science/observations', {
          params: { status: 'all', limit: 200 },
        })).then(({ items }) => items.map((item): ModerationItem => ({
        id: item.id,
        contentType: 'observation',
        species: item.commonName ?? item.scientificName ?? 'Unidentified species',
        scientificName: item.scientificName ?? '',
        thumbnail: item.imageUrl
          ? new URL(item.imageUrl, client.defaults.baseURL ?? window.location.origin).toString()
          : null,
        location: `${item.latitude}, ${item.longitude}`,
        confidence: item.matchScore === null ? null : Math.round(item.matchScore * 100),
        uploaderRef: `User ${item.userId.slice(0, 8)}`,
        submittedAt: item.createdAt,
        status: item.status,
      }))));
    }

    if (
      permissionCodes.includes('biodiversity.species.approve') ||
      permissionCodes.includes('biodiversity.observations.review')
    ) {
      requests.push(
        request<{ items: {
          id: string;
          proposedBy: string;
          suggestedSpeciesKey: string | null;
          commonName: string;
          scientificName: string | null;
          description: string | null;
          habitatDescription: string | null;
          distributionDescription: string | null;
          status: 'pending' | 'approved' | 'rejected';
          reviewNotes?: string | null;
          createdAt: string;
          imageUrl?: string | null;
        }[] }>(() => client.get('/admin/science/species-proposals', {
          params: { status: 'all', limit: 200 },
        })).then(({ items }) => items.map((item): ModerationItem => ({
        id: item.id,
        contentType: 'species_proposal',
        species: item.commonName,
        scientificName: item.scientificName ?? (item.suggestedSpeciesKey ? `Key: ${item.suggestedSpeciesKey}` : ''),
        thumbnail: item.imageUrl
          ? new URL(item.imageUrl, client.defaults.baseURL ?? window.location.origin).toString()
          : null,
        location: item.distributionDescription || item.habitatDescription || item.description || 'Client species proposal',
        confidence: null,
        uploaderRef: item.proposedBy ? `User ${item.proposedBy.slice(0, 8)}` : 'Citizen contributor',
        submittedAt: item.createdAt,
        status: item.status,
        moderationReason: item.reviewNotes ?? null,
      }))));
    }

    if (permissionCodes.includes('community.posts.moderate')) {
      requests.push(
        request<{ items: {
          id: string;
          body: string;
          authorDisplayName: string | null;
          createdAt: string;
          status: 'pending' | 'active' | 'hidden' | 'deleted';
          imageUrl: string | null;
          moderationReason?: string | null;
        }[] }>(() => client.get('/admin/community/posts', {
          params: { status: 'all', limit: 200 },
        })).then(({ items }) => items.map((item): ModerationItem => ({
        id: item.id,
        contentType: 'post',
        species: item.body,
        scientificName: '',
        thumbnail: item.imageUrl
          ? new URL(item.imageUrl, client.defaults.baseURL ?? window.location.origin).toString()
          : null,
        location: 'Community post',
        confidence: null,
        uploaderRef: item.authorDisplayName ?? 'Community member',
        submittedAt: item.createdAt,
        status: POST_STATUS_MAP[item.status],
        moderationReason: item.moderationReason ?? null,
      }))));
    }

    if (permissionCodes.includes('community.comments.moderate')) {
      requests.push(
        request<{ items: {
          id: string;
          postId: string;
          authorUserId: string | null;
          authorDisplayName?: string | null;
          body: string;
          status: 'active' | 'hidden' | 'deleted';
          createdAt: string;
          imageUrl?: string | null;
          moderationReason?: string | null;
        }[] }>(() => client.get('/admin/community/comments', {
          params: { status: 'all', limit: 200 },
        })).then(({ items }) => items.map((item): ModerationItem => ({
        id: item.id,
        contentType: 'comment',
        species: item.body,
        scientificName: '',
        thumbnail: item.imageUrl
          ? new URL(item.imageUrl, client.defaults.baseURL ?? window.location.origin).toString()
          : null,
        location: 'Community comment',
        confidence: null,
        uploaderRef: item.authorDisplayName ?? (item.authorUserId ? `User ${item.authorUserId.slice(0, 8)}` : 'Community member'),
        submittedAt: item.createdAt,
        status: COMMENT_STATUS_MAP[item.status],
        moderationReason: item.moderationReason ?? null,
      }))));
    }

    const merged = (await Promise.all(requests)).flat();
    return merged.sort((a, b) => new Date(b.submittedAt).getTime() - new Date(a.submittedAt).getTime());
  },

  async setModerationStatus(item, status: ModerationStatus, reason?: string | null) {
    const { id, contentType } = item;
    const cleanReason = reason?.trim() || null;
    if (contentType === 'post') {
      const postStatus = status === 'approved' ? 'active' : status === 'rejected' ? 'hidden' : 'pending';
      await request(() =>
        client.patch(`/admin/community/posts/${encodeURIComponent(id)}`, {
          status: postStatus,
          reason: postStatus === 'hidden' ? cleanReason : null,
        }),
      );
    } else if (contentType === 'comment') {
      // Never send 'pending' for comments: the queue only lists
      // active|hidden|deleted, so a pending comment would vanish entirely.
      const commentStatus = status === 'rejected' ? 'hidden' : 'active';
      await request(() =>
        client.patch(`/admin/community/comments/${encodeURIComponent(id)}`, {
          status: commentStatus,
          reason: commentStatus === 'hidden' ? cleanReason : null,
        }),
      );
    } else if (contentType === 'species_proposal') {
      const propStatus = status === 'deleted' ? 'rejected' : status;
      await request(() =>
        client.patch(`/admin/science/species-proposals/${encodeURIComponent(id)}/review`, {
          status: propStatus,
          reviewNotes: propStatus === 'rejected' ? cleanReason : null,
        }),
      );
    } else {
      await request(() =>
        client.patch(`/admin/science/observations/${encodeURIComponent(id)}/review`, {
          status,
          reason: status === 'rejected' ? cleanReason : null,
        }),
      );
    }
    return {
      ...item,
      status: contentType === 'comment' && status === 'pending' ? 'approved' : status,
      moderationReason: status === 'rejected' ? cleanReason : null,
    };
  },

  async listReports(status: ReportStatus) {
    const result = await request<{ items: ContentReport[] }>(() =>
      client.get('/admin/community/reports', {
        params: { status, limit: 200 },
      }),
    );
    return result.items;
  },

  async reviewReport(id, status, resolution) {
    await request(() =>
      client.patch(`/admin/community/reports/${encodeURIComponent(id)}`, {
        status,
        resolution: resolution ?? null,
      }),
    );
  },

  async listSupportTickets() {
    const result = await request<{ items: SupportTicket[] }>(() =>
      client.get('/support', { params: { limit: 200 } }),
    );
    return result.items;
  },

  async getSupportTicket(id) {
    return request<SupportTicketDetail>(() =>
      client.get(`/support/${encodeURIComponent(id)}`),
    );
  },

  async replySupportTicket(id, body, status) {
    await request(() =>
      client.post(`/support/${encodeURIComponent(id)}/reply`, {
        body,
        ...(status ? { status } : {}),
      }),
    );
  },

  async updateSupportTicketStatus(id, status) {
    await request(() =>
      client.patch(`/support/${encodeURIComponent(id)}`, { status }),
    );
  },

  async listSpecies({ q, threatened, missingImages, offset, limit }: ListSpeciesParams): Promise<ListSpeciesResult> {
    const response = await request<{
      items: {
        speciesKey: string;
        commonName: string | null;
        scientificName: string | null;
        conservationStatus: string | null;
        colorHex: string | null;
        observationCount: number;
        updatedAt: string;
        imageUrl: string | null;
      }[];
      total: number;
      count?: number;
    }>(() =>
      client.get('/admin/science/species', {
        params: { q: q?.trim() || undefined, threatened, missingImages, offset, limit },
      }),
    );

    const items: Species[] = response.items.map((item) => ({
      id: item.speciesKey,
      commonName: item.commonName ?? 'Unnamed species',
      scientificName: item.scientificName ?? '',
      colorHex: item.colorHex,
      status: validStatus(item.conservationStatus),
      observations: item.observationCount ?? 0,
      updatedAt: item.updatedAt,
      imageUrl: item.imageUrl
        ? new URL(item.imageUrl, client.defaults.baseURL ?? window.location.origin).toString()
        : null,
    }));

    return { items, total: response.total ?? response.count ?? items.length };
  },

  async getSpecies(id) {
    const item = await request<{
      speciesKey: string;
      commonName: string;
      scientificName: string | null;
      localName: string | null;
      colorDescription: string | null;
      habitatDescription: string | null;
      distributionDescription: string | null;
      warningText: string | null;
      description: string | null;
      conservationStatus: string | null;
      colorHex: string | null;
      observationCount?: number;
      updatedAt?: string;
      imageUrl: string | null;
      media: {
        id: string;
        imageUrl: string;
        altText: string | null;
        photographer: string | null;
        licenseName: string | null;
        createdAt: string | null;
      }[];
    }>(() => client.get(`/admin/science/species/${encodeURIComponent(id)}`));
    const baseUrl = client.defaults.baseURL ?? window.location.origin;
    return {
      id: item.speciesKey,
      commonName: item.commonName,
      scientificName: item.scientificName ?? '',
      localName: item.localName,
      colorDescription: item.colorDescription,
      colorHex: item.colorHex,
      habitatDescription: item.habitatDescription,
      distributionDescription: item.distributionDescription,
      warningText: item.warningText,
      description: item.description,
      status: validStatus(item.conservationStatus),
      observations: item.observationCount ?? 0,
      updatedAt: item.updatedAt ?? '',
      imageUrl: item.imageUrl
        ? new URL(item.imageUrl, baseUrl).toString()
        : null,
      media: (item.media ?? []).map((media): SpeciesMedia => ({
        ...media,
        imageUrl: new URL(media.imageUrl, baseUrl).toString(),
      })),
    };
  },

  async createSpecies(input: SpeciesInput) {
    await request(() => client.post('/admin/science/species', input));
    return liveDriver.getSpecies(input.speciesKey);
  },

  async updateSpecies(id, input) {
    await request(() =>
      client.put(`/admin/science/species/${encodeURIComponent(id)}`, input),
    );
    return liveDriver.getSpecies(id);
  },

  async deleteSpecies(id) {
    await request(() =>
      client.delete(`/admin/science/species/${encodeURIComponent(id)}`),
    );
  },

  async uploadSpeciesImage(id, file, metadata) {
    const form = new FormData();
    form.append('file', file);
    if (metadata.altText) form.append('altText', metadata.altText);
    if (metadata.photographer) form.append('photographer', metadata.photographer);
    if (metadata.licenseName) form.append('licenseName', metadata.licenseName);
    const media = await request<SpeciesMedia>(() =>
      client.post(
        `/admin/science/species/${encodeURIComponent(id)}/media/upload`,
        form,
        { headers: { 'Content-Type': 'multipart/form-data' } },
      ),
    );
    return {
      ...media,
      imageUrl: new URL(
        media.imageUrl,
        client.defaults.baseURL ?? window.location.origin,
      ).toString(),
    };
  },

  async deleteSpeciesImage(id, mediaId) {
    await request(() =>
      client.delete(
        `/admin/science/species/${encodeURIComponent(id)}/media/${encodeURIComponent(mediaId)}`,
      ),
    );
  },

  async listScanReports() {
    const result = await request<{ items: {
      id: string;
      scan_id: string;
      feedback_type: string;
      correct_species_key: string | null;
      comment: string | null;
      created_at: string;
      suggested_species: string | null;
      predicted_species: string | null;
      match_score: number | null;
      reporter_ref: string;
    }[]; total: number }>(() => client.get('/admin/ai-feedback', { params: { limit: 200 } }));

    return {
      items: result.items.map((item): ScanFeedback => ({
        id: item.id,
        scanId: item.scan_id,
        feedbackType: item.feedback_type,
        species: item.predicted_species ?? 'Unknown species',
        suggestedSpecies: item.suggested_species,
        confidence: item.match_score,
        reporterRef: item.reporter_ref,
        comment: item.comment,
        reportedAt: item.created_at,
      })),
      total: result.total,
    };
  },
};
