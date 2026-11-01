import { ArrowLeft, Home, ShieldAlert } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

import { Button } from '../components/ui/Button';
import { homeRoute } from '../rbac/permissions';
import { useAuthStore } from '../store/authStore';
import { ROLE_LABELS } from '../types';

export function Forbidden() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const permissionCodes = useAuthStore((s) => s.permissionCodes);

  // First screen this role may open — so "go home" never loops back here.
  const home = user ? homeRoute(user.role, permissionCodes) : '/login';
  // A role without any allowed screen (or signed out) must return to sign-in.
  const signedOutRoute = home === '/403';
  const buttonLabel = signedOutRoute
    ? 'Back to Sign in'
    : home === '/'
      ? 'Return to Dashboard'
      : 'Go to my workspace';

  return (
    <div className="flex min-h-[70vh] items-center justify-center px-5">
      <div className="w-full max-w-md rounded-card border border-line bg-panel px-8 py-10 text-center shadow-card">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-lime-100 text-forest-800">
          <ShieldAlert size={30} />
        </span>
        <h2 className="mt-5 text-lg font-bold text-ink">
          You don&apos;t have permission to access this page
        </h2>
        <p className="mt-2 text-[13.5px] text-ink-muted">
          {user ? (
            <>
              Your role (
              <span className="font-semibold text-ink-soft">{ROLE_LABELS[user.role]}</span>
              ) does not include this permission.
            </>
          ) : (
            'This area is restricted to admin accounts.'
          )}{' '}
          If you think this is a mistake, ask an administrator to update your role.
        </p>
        <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-center">
          <Button variant="secondary" icon={<ArrowLeft size={15} />} onClick={() => navigate(-1)}>
            Go Back
          </Button>
          <Button
            icon={<Home size={15} />}
            onClick={() => navigate(signedOutRoute ? '/login' : home)}
          >
            {buttonLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
