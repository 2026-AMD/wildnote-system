import { Bell, LogOut, Search } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';

import { Avatar } from '../ui/Avatar';
import type { SessionUser } from '../../types';

const PAGE_TITLES: Record<string, string> = {
  '/': 'System Overview',
  '/users': 'User Management',
  '/challenges': 'Challenges',
  '/roles': 'Roles & Permissions',
  '/gamification': 'Gamification & Leaderboard',
  '/ai-api': 'AI & API',
  '/moderation': 'Content Moderation',
  '/ai-feedback': 'AI Feedback Loop',
};

function pageTitle(pathname: string): string {
  if (PAGE_TITLES[pathname]) return PAGE_TITLES[pathname];
  if (pathname.startsWith('/users/')) return 'Account Details';
  return 'Wildnote Admin';
}

interface TopbarProps {
  user: SessionUser | null;
  onLogout: () => void;
}

export function Topbar({ user, onLogout }: TopbarProps) {
  const { pathname } = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, []);

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-4 border-b border-line bg-panel/85 px-5 backdrop-blur lg:px-8">
      <h1 className="text-lg font-bold text-ink">{pageTitle(pathname)}</h1>

      <div className="ml-auto flex items-center gap-3">
        {/* Search */}
        <div className="relative hidden sm:block">
          <Search
            size={15}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted"
          />
          <input
            type="search"
            placeholder="Search…"
            className="h-9 w-48 rounded-xl border border-line-strong bg-cream pl-9 pr-3 text-[13px] text-ink placeholder:text-ink-muted focus:w-64 focus:outline-none focus:ring-2 focus:ring-forest-900/20 transition-all"
          />
        </div>

        {/* Notifications */}
        <button
          className="relative flex h-9 w-9 items-center justify-center rounded-xl text-ink-soft hover:bg-cream transition-colors"
          aria-label="Notifications"
        >
          <Bell size={18} />
          <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-danger" />
        </button>

        {/* Avatar menu */}
        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="flex items-center gap-2 rounded-xl p-1 hover:bg-cream transition-colors"
          >
            <Avatar name={user?.displayName ?? ''} size={34} />
          </button>
          {menuOpen && (
            <div className="absolute right-0 mt-2 w-56 rounded-card border border-line bg-panel shadow-pop p-1.5">
              <div className="px-3 py-2">
                <p className="text-sm font-semibold text-ink truncate">{user?.displayName}</p>
                <p className="text-xs text-ink-muted truncate">{user?.email}</p>
              </div>
              <div className="my-1 border-t border-line" />
              <button
                onClick={onLogout}
                className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-[13px] font-medium text-danger hover:bg-danger-bg transition-colors"
              >
                <LogOut size={15} />
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
