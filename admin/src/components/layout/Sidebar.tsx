import {
  Gauge,
  ExternalLink,
  Inbox,
  Leaf,
  ShieldCheck,
  Sparkles,
  Trees,
  Trophy,
  Users,
  ClipboardCheck,
  Flag,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { NavLink } from 'react-router-dom';

import { Avatar } from '../ui/Avatar';
import { useCan, type Perm } from '../../rbac/permissions';
import type { SessionUser } from '../../types';

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  perm: Perm;
}

// Order matters: this is the sidebar order. Items whose permission the
// signed-in role lacks are hidden entirely (RBAC — Section C).
const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: Gauge, perm: 'dashboard.view' },
  { to: '/users', label: 'User Management', icon: Users, perm: 'users.view' },
  { to: '/roles', label: 'Roles & Permissions', icon: ShieldCheck, perm: 'roles.manage' },
  { to: '/gamification', label: 'Gamification & Challenges', icon: Trophy, perm: 'gamification.manage' },
  { to: '/moderation', label: 'Content Moderation', icon: ClipboardCheck, perm: 'moderation.review' },
  { to: '/reports', label: 'Content Reports', icon: Inbox, perm: 'reports.view' },
  { to: '/species', label: 'Species Catalogue', icon: Trees, perm: 'species.view' },
  { to: '/ai-feedback', label: 'AI Feedback', icon: Flag, perm: 'aiFeedback.review' },
  { to: '/ai-api', label: 'AI & API', icon: Sparkles, perm: 'ai.quota' },
];

interface SidebarProps {
  user: SessionUser | null;
}

export function Sidebar({ user }: SidebarProps) {
  const can = useCan();
  const visibleItems = NAV_ITEMS.filter((item) => can(item.perm));

  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col bg-forest-950 text-white lg:flex">
      {/* Brand */}
      <div className="flex items-center gap-2.5 px-5 pt-6 pb-7">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-500 text-forest-950">
          <Leaf size={20} />
        </span>
        <div>
          <p className="text-[15px] font-bold leading-tight">Wildnote</p>
          <p className="text-[11px] text-lime-300/80 leading-tight">Admin Console</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 space-y-1 px-3 overflow-y-auto">
        {visibleItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium transition-colors ${
                isActive
                  ? 'bg-lime-500 text-forest-950 shadow-sm'
                  : 'text-white/70 hover:bg-white/8 hover:text-white'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer: to citizen app + admin profile */}
      <div className="border-t border-white/10 p-3 space-y-2">
        <a
          href="http://localhost:8081"
          target="_blank"
          rel="noreferrer"
          className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium text-white/70 hover:bg-white/8 hover:text-white transition-colors"
        >
          <ExternalLink size={18} />
          To Citizen App
        </a>
        {user && (
          <div className="flex items-center gap-3 rounded-xl bg-white/6 px-3 py-2.5">
            <Avatar name={user.displayName} size={32} />
            <div className="min-w-0">
              <p className="truncate text-[13px] font-semibold">{user.displayName}</p>
              <p className="truncate text-[11px] text-lime-300/80">{user.email}</p>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
