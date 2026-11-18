import { useAuthStore } from '../store/authStore';
import type { RoleCode } from '../types';

// ---------------------------------------------------------------------------
// The backend permission codes are translated into console route permissions here.
// ---------------------------------------------------------------------------

export type Perm =
  | 'dashboard.view'
  | 'users.view'
  | 'users.manage'
  | 'users.ban'
  | 'challenges.manage'
  | 'gamification.manage'
  | 'roles.manage'
  | 'ai.configure'
  | 'ai.quota'
  | 'moderation.review'
  | 'reports.view'
  | 'species.view'
  | 'aiFeedback.review';

const PERMISSION_CODES: Record<Perm, string[]> = {
  'dashboard.view': [
    'auth.users.view',
    'auth.users.manage',
    'auth.roles.assign',
    'biodiversity.observations.review',
    'biodiversity.species.create',
    'biodiversity.species.update',
    'biodiversity.species.approve',
    'biodiversity.media.manage',
    'community.posts.moderate',
    'community.comments.moderate',
    'community.events.manage',
    'community.challenges.manage',
    'ai.feedback.review',
    'ai.quota.view',
  ],
  'users.view': ['auth.users.view', 'auth.users.manage'],
  'users.manage': ['auth.users.manage'],
  'users.ban': ['auth.users.manage'],
  'challenges.manage': ['community.challenges.manage', 'community.events.manage'],
  'gamification.manage': ['community.events.manage', 'community.challenges.manage'],
  'roles.manage': ['auth.roles.assign'],
  'ai.configure': [],
  'ai.quota': ['ai.quota.view'],
  'moderation.review': [
    'biodiversity.observations.review',
    'biodiversity.species.approve',
    'community.posts.moderate',
    'community.comments.moderate',
  ],
  'species.view': [
    'biodiversity.species.create',
    'biodiversity.species.update',
    'biodiversity.species.approve',
    'biodiversity.media.manage',
  ],
  'reports.view': [
    'community.posts.moderate',
    'community.comments.moderate',
  ],
  'aiFeedback.review': ['ai.feedback.review'],
};
const ALL_PERMISSION_CODES = new Set(Object.values(PERMISSION_CODES).flat());

export function can(
  role: RoleCode | undefined | null,
  perm: Perm,
  permissionCodes: string[] = [],
): boolean {
  if (!role) return false;
  if (role === 'SUPER_ADMIN') return true;
  if (perm === 'ai.configure') {
    return false;
  }
  const required = PERMISSION_CODES[perm];
  if (perm === 'dashboard.view') return permissionCodes.some((code) => ALL_PERMISSION_CODES.has(code));
  return required.some((code) => permissionCodes.includes(code));
}

/** Every guarded route and the permission it needs (order = sidebar order). */
export const ROUTES: { to: string; perm: Perm }[] = [
  { to: '/', perm: 'dashboard.view' },
  { to: '/users', perm: 'users.view' },
  { to: '/challenges', perm: 'challenges.manage' },
  { to: '/roles', perm: 'roles.manage' },
  { to: '/gamification', perm: 'gamification.manage' },
  { to: '/moderation', perm: 'moderation.review' },
  { to: '/reports', perm: 'reports.view' },
  { to: '/species', perm: 'species.view' },
  { to: '/ai-feedback', perm: 'aiFeedback.review' },
  { to: '/ai-api', perm: 'ai.quota' },
];

/** First screen this role is allowed to open — used by the 403 page so
 *  "go home" never bounces back into another forbidden route. */
export function homeRoute(role: RoleCode | undefined | null, permissionCodes: string[] = []): string {
  return ROUTES.find((r) => can(role, r.perm, permissionCodes))?.to ?? '/403';
}

/** Hook: returns a checker bound to the currently signed-in role. */
export function useCan(): (perm: Perm) => boolean {
  const role = useAuthStore((s) => s.user?.role);
  const permissionCodes = useAuthStore((s) => s.permissionCodes);
  return (perm: Perm) => can(role, perm, permissionCodes);
}
