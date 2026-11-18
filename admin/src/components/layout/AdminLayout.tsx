import { Flag, Gauge, ClipboardCheck, Inbox, LogOut, ShieldCheck, Sparkles, Target, Trees, Trophy, Users } from 'lucide-react';
import { useEffect } from 'react';
import { Navigate, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';

import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import { useCan, type Perm } from '../../rbac/permissions';
import { useAuthStore } from '../../store/authStore';

const MOBILE_NAV: { to: string; label: string; icon: typeof Gauge; end: boolean; perm: Perm }[] = [
  { to: '/', label: 'Overview', icon: Gauge, end: true, perm: 'dashboard.view' },
  { to: '/users', label: 'Users', icon: Users, end: false, perm: 'users.view' },
  { to: '/challenges', label: 'Challenges', icon: Target, end: false, perm: 'challenges.manage' },
  { to: '/roles', label: 'Roles', icon: ShieldCheck, end: false, perm: 'roles.manage' },
  { to: '/gamification', label: 'Events', icon: Trophy, end: false, perm: 'gamification.manage' },
  { to: '/moderation', label: 'Moderation', icon: ClipboardCheck, end: false, perm: 'moderation.review' },
  { to: '/reports', label: 'Reports', icon: Inbox, end: false, perm: 'reports.view' },
  { to: '/species', label: 'Species', icon: Trees, end: false, perm: 'species.view' },
  { to: '/ai-feedback', label: 'AI Feedback', icon: Flag, end: false, perm: 'aiFeedback.review' },
  { to: '/ai-api', label: 'AI & API', icon: Sparkles, end: false, perm: 'ai.quota' },
];

export function AdminLayout() {
  const status = useAuthStore((s) => s.status);
  const user = useAuthStore((s) => s.user);
  const permissionsError = useAuthStore((s) => s.permissionsError);
  const refreshPermissions = useAuthStore((s) => s.refreshPermissions);
  const logout = useAuthStore((s) => s.logout);
  const can = useCan();
  const navigate = useNavigate();
  const location = useLocation();
  const visibleMobileNav = MOBILE_NAV.filter((item) => can(item.perm));

  useEffect(() => {
    if (status === 'authenticated') {
      void refreshPermissions();
    }
  }, [status, location.pathname, refreshPermissions]);

  useEffect(() => {
    function onFocus() {
      void refreshPermissions();
    }
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [refreshPermissions]);

  if (status === 'loading') {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas">
        <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-line-strong border-t-forest-900" />
      </div>
    );
  }

  if (status !== 'authenticated') {
    return <Navigate to="/login" replace />;
  }

  async function handleLogout() {
    await logout();
    navigate('/login', { replace: true });
  }

  return (
    <div className="min-h-screen bg-canvas">
      <Sidebar user={user} />

      <div className="lg:pl-60">
        <Topbar user={user} onLogout={() => void handleLogout()} />

        {/* Mobile nav (sidebar is desktop-only) */}
        <nav className="flex gap-1 overflow-x-auto border-b border-line bg-panel px-3 py-2 lg:hidden">
          {visibleMobileNav.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] font-medium transition-colors ${
                  isActive ? 'bg-forest-900 text-white' : 'text-ink-soft hover:bg-cream'
                }`
              }
            >
              <Icon size={15} />
              {label}
            </NavLink>
          ))}
          <button
            onClick={() => void handleLogout()}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] font-medium text-danger hover:bg-danger-bg transition-colors ml-auto"
          >
            <LogOut size={15} />
            Out
          </button>
        </nav>

        <main className="px-5 py-6 lg:px-8 lg:py-7">
          {permissionsError && (
            <p role="alert" className="mb-4 rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
              Could not load your role permissions: {permissionsError}
            </p>
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
