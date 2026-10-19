import { Role } from '../types/auth';

export const ROLE_LABELS: Record<Role, string> = {
  CITIZEN: 'Citizen',
  SCIENCE_MOD: 'Science Moderator',
  COMMUNITY_MGR: 'Community Manager',
  SUPER_ADMIN: 'Super Admin',
};

// App mobile chỉ phục vụ Citizen — 3 role admin chạy trên web desktop
export const APP_MOBILE_ROLES: Role[] = ['CITIZEN'];

export function canUseMobileApp(role: Role): boolean {
  return APP_MOBILE_ROLES.includes(role);
}
