import { Leaf, Lock, User } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';

import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { useAuthStore } from '../store/authStore';
import { driver } from '../api/drivers';

export function Login() {
  const status = useAuthStore((s) => s.status);
  const loggingIn = useAuthStore((s) => s.loggingIn);
  const loginError = useAuthStore((s) => s.loginError);
  const login = useAuthStore((s) => s.login);
  const navigate = useNavigate();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [step, setStep] = useState<'login' | 'email' | 'otp' | 'password'>('login');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [resetBusy, setResetBusy] = useState(false);
  const [resetError, setResetError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  if (status === 'authenticated') {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const ok = await login(username, password);
    if (ok) navigate('/', { replace: true });
  }

  function backToLogin() {
    setStep('login');
    setResetToken('');
    setOtp('');
    setNewPassword('');
    setConfirmation('');
    setResetError(null);
    setNotice(null);
  }

  async function recover(e: FormEvent) {
    e.preventDefault();
    if (resetBusy) return;
    setResetBusy(true);
    setResetError(null);
    try {
      if (step === 'email') {
        await driver.forgotPassword(email);
        setStep('otp');
        setNotice('If this email is registered, a 6-digit code has been sent to its inbox.');
      } else if (step === 'otp') {
        setResetToken(await driver.verifyResetOtp(email, otp));
        setStep('password');
        setNotice(null);
      } else if (step === 'password') {
        if (newPassword !== confirmation) throw new Error('Passwords do not match.');
        await driver.resetPassword(resetToken, newPassword);
        backToLogin();
        setPassword('');
        setNotice('Password updated. Sign in with your username and new password.');
      }
    } catch (error) {
      setResetError(error instanceof Error ? error.message : 'Could not reset the password.');
    } finally {
      setResetBusy(false);
    }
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

          <h2 className="text-2xl font-bold text-ink">{step === 'login' ? 'Welcome back!' : 'Reset password'}</h2>
          <p className="mt-1.5 text-sm text-ink-muted">
            {step === 'login' ? 'Sign in with the username and password assigned by your Super Admin.' : 'Use the recovery email registered for your admin account.'}
          </p>

          {notice && <p role="status" className="mt-4 text-sm text-forest-900">{notice}</p>}
          {step === 'login' ? (
          <form onSubmit={(e) => void onSubmit(e)} className="mt-7 space-y-4">
            <Input
              label="Username"
              type="text"
              autoComplete="username"
              required
              placeholder="admin"
              iconLeft={<User size={16} />}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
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
            <button type="button" disabled={loggingIn} className="w-full text-sm text-forest-900 underline"
              onClick={() => { setStep('email'); setNotice(null); setResetError(null); }}>
              Forgot password?
            </button>
          </form>
          ) : (
            <form onSubmit={(e) => void recover(e)} className="mt-7 space-y-4">
              {step === 'email' && (
                <Input label="Recovery email" type="email" autoComplete="email" required
                  value={email} onChange={(e) => setEmail(e.target.value)} placeholder="yourname@gmail.com" />
              )}
              {step === 'otp' && (
                <Input label="Email verification code" autoComplete="one-time-code" inputMode="numeric"
                  pattern="[0-9]{6}" maxLength={6} required value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))} hint="Enter the 6-digit code sent to your recovery email." />
              )}
              {step === 'password' && <>
                <Input label="New password" type="password" autoComplete="new-password" minLength={8} maxLength={128}
                  required value={newPassword} onChange={(e) => setNewPassword(e.target.value)}
                  hint="At least 8 characters, including a letter and a number." />
                <Input label="Confirm new password" type="password" autoComplete="new-password" required
                  value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
              </>}
              {resetError && <p role="alert" className="rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">{resetError}</p>}
              <Button type="submit" size="lg" loading={resetBusy} className="w-full">
                {step === 'email' ? 'Send code' : step === 'otp' ? 'Verify code' : 'Save new password'}
              </Button>
              <button type="button" disabled={resetBusy} onClick={backToLogin} className="w-full text-sm text-forest-900 underline">Back to sign in</button>
            </form>
          )}

          <p className="mt-6 text-center text-[13px] text-ink-muted">
            Access is restricted to the three admin roles — each one sees only its
            own screens.
          </p>
        </div>
      </div>
    </div>
  );
}
