import { Leaf, Lock, Mail } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';

import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { useAuthStore } from '../store/authStore';

export function Login() {
  const status = useAuthStore((s) => s.status);
  const loggingIn = useAuthStore((s) => s.loggingIn);
  const loginError = useAuthStore((s) => s.loginError);
  const login = useAuthStore((s) => s.login);
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  if (status === 'authenticated') {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const ok = await login(email, password);
    if (ok) navigate('/', { replace: true });
  }

  return (
    <div className="flex min-h-screen">
      {/* Left: hero panel (desktop only) */}
      <div className="relative hidden w-[44%] shrink-0 overflow-hidden md:block">
        <img
          src="/login-hero.png"
          alt="Rainforest fern"
          className="absolute inset-0 h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-forest-950/90 via-forest-950/30 to-forest-950/40" />
        <div className="relative flex h-full flex-col justify-between p-10 text-white">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-500 text-forest-950">
              <Leaf size={20} />
            </span>
            <span className="text-lg font-bold">Wildnote</span>
          </div>
          <div>
            <h1 className="font-display text-4xl font-bold leading-tight">
              Protect.
              <br />
              Explore.
              <br />
              Connect.
            </h1>
            <p className="mt-4 max-w-sm text-sm text-white/75">
              The admin console for managing Wildnote's citizen-science community,
              species data and platform settings.
            </p>
          </div>
        </div>
      </div>

      {/* Right: form */}
      <div className="flex flex-1 items-center justify-center bg-cream px-5 py-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2.5 md:hidden">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-500 text-forest-950">
              <Leaf size={20} />
            </span>
            <span className="text-lg font-bold text-ink">Wildnote</span>
          </div>

          <h2 className="text-2xl font-bold text-ink">Welcome back!</h2>
          <p className="mt-1.5 text-sm text-ink-muted">
            Sign in to the Wildnote Admin Console
          </p>

          <form onSubmit={(e) => void onSubmit(e)} className="mt-7 space-y-4">
            <Input
              label="Email address or admin username"
              type="text"
              autoComplete="username"
              required
              placeholder="admin"
              iconLeft={<Mail size={16} />}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <Input
              label="Password"
              type="password"
              autoComplete="current-password"
              required
              placeholder="••••••••"
              iconLeft={<Lock size={16} />}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            {loginError && (
              <p className="rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">
                {loginError}
              </p>
            )}

            <Button type="submit" size="lg" loading={loggingIn} className="w-full">
              Log in
            </Button>
          </form>

          <p className="mt-6 text-center text-[13px] text-ink-muted">
            Access is restricted to the three admin roles — each one sees only its
            own screens.
          </p>
        </div>
      </div>
    </div>
  );
}
