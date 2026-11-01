import { Navigate, Outlet } from 'react-router-dom';

import { useAuthStore } from '../../store/authStore';

// Outer gate for the whole admin area: only authentication lives here.
// Per-route permission checks are handled by <RequirePerm> inside.
export function AdminGate() {
  const status = useAuthStore((s) => s.status);

  if (status === 'loading') {
    return (
      <div
        role="status"
        aria-label="Checking admin session"
        className="flex min-h-screen items-center justify-center bg-canvas"
      >
        <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-line-strong border-t-forest-900" />
      </div>
    );
  }

  if (status !== 'authenticated') {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}
