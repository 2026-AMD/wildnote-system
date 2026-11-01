const PERMISSION_LABELS: Record<string, string> = {
  'auth.users.view': 'View user accounts',
  'auth.users.manage': 'Manage accounts and status',
  'auth.roles.assign': 'Manage roles and permissions',
  'biodiversity.species.create': 'Create species records',
  'biodiversity.species.update': 'Edit species records',
  'biodiversity.species.approve': 'Approve species proposals',
  'biodiversity.media.manage': 'Upload and manage species images',
  'biodiversity.observations.review': 'Review biodiversity observations',
  'community.posts.moderate': 'Review and moderate community posts',
  'community.comments.moderate': 'Moderate community comments',
  'community.events.manage': 'Manage community events',
  'community.challenges.manage': 'Manage conservation challenges',
  'ai.feedback.review': 'Review AI scan feedback',
  'ai.quota.view': 'View AI service health and quota',
};

export function permissionLabel(code: string): string {
  return PERMISSION_LABELS[code] ?? code;
}
