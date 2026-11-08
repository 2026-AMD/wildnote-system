import { Platform } from 'react-native';

import {
  ApiError,
  AuthSession,
  OtpPurpose,
  TokenPair,
  User,
  VerifyOtpResult,
} from '../../types/auth';
import { AuthDriver, RegisterInput } from './types';

const ACCESS_TTL_SECONDS = 30 * 60;
const REFRESH_TTL_MS = 14 * 24 * 60 * 60 * 1000;
const OTP_TTL_MS = 5 * 60 * 1000;
const OTP_MAX_ATTEMPTS = 3;
const RESEND_COOLDOWN_MS = 60 * 1000;
// Khớp AUTH_SIGNOUT_COOLDOWN_DAYS=7 của service_auth (chỉ áp trên web).
const SIGN_OUT_COOLDOWN_MS = 7 * 24 * 60 * 60 * 1000;

interface StoredUser {
  user: User;
  password: string;
  createdAt: number;
}

interface OtpRecord {
  code: string;
  expiresAt: number;
  attempts: number;
  lastSentAt: number;
}

const users = new Map<string, StoredUser>();
const otps = new Map<string, OtpRecord>();
const resetTokens = new Map<string, { email: string; expiresAt: number }>();
const deletionTokens = new Map<string, { userId: string; expiresAt: number }>();
const sessions = new Map<string, string>();
const refreshTokens = new Map<string, { userId: string; expiresAt: number }>();
const lastOtpHint = new Map<string, string>();

users.set('demo@wildnote.app', {
  password: 'Demo123!',
  createdAt: Date.now() - 30 * 24 * 60 * 60 * 1000, // >7 ngày → sign-out web OK
  user: {
    id: 'user_demo',
    email: 'demo@wildnote.app',
    displayName: 'Demo Explorer',
    role: 'CITIZEN',
    emailVerified: true,
  },
});

function delay(ms = 500) {
  return new Promise((resolve) => setTimeout(resolve, ms + Math.random() * 300));
}

function randomDigits(length: number): string {
  let out = '';
  for (let i = 0; i < length; i += 1) {
    out += Math.floor(Math.random() * 10).toString();
  }
  return out;
}

function makeAccessToken(user: User): string {
  const payload = encodeURIComponent(
    JSON.stringify({
      sub: user.id,
      role: user.role,
      exp: Math.floor(Date.now() / 1000) + ACCESS_TTL_SECONDS,
    }),
  );
  return `dev.${payload}.sig`;
}

function issueTokens(user: User): TokenPair {
  const accessToken = makeAccessToken(user);
  const refreshToken = `dev_rt_${user.id}_${Date.now()}_${Math.random().toString(36).slice(2)}`;
  refreshTokens.set(refreshToken, {
    userId: user.id,
    expiresAt: Date.now() + REFRESH_TTL_MS,
  });
  sessions.set(accessToken, user.id);
  return { accessToken, refreshToken, expiresIn: ACCESS_TTL_SECONDS };
}

function findByUserId(id: string): StoredUser | undefined {
  for (const stored of users.values()) {
    if (stored.user.id === id) return stored;
  }
  return undefined;
}

function otpKey(email: string, purpose: OtpPurpose) {
  return `${email.toLowerCase()}::${purpose}`;
}

function issueOtp(email: string, purpose: OtpPurpose) {
  const code = randomDigits(6);
  otps.set(otpKey(email, purpose), {
    code,
    expiresAt: Date.now() + OTP_TTL_MS,
    attempts: 0,
    lastSentAt: Date.now(),
  });
  lastOtpHint.set(email.toLowerCase(), code);
  console.log(`[DEV OTP] ${email} (${purpose}): ${code}`);
}

function findUserByEmail(email: string): StoredUser | undefined {
  return users.get(email.toLowerCase());
}

export const devDriver: AuthDriver = {
  async register({ email, password, displayName }: RegisterInput) {
    await delay();
    const key = email.trim().toLowerCase();
    if (users.has(key)) {
      throw new ApiError('EMAIL_TAKEN', 'This email is already registered.', 409);
    }
    const user: User = {
      id: `user_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      email: key,
      displayName: displayName.trim(),
      role: 'CITIZEN',
      emailVerified: false,
    };
    users.set(key, { user, password, createdAt: Date.now() });
    issueOtp(key, 'signup');
    return { userId: user.id };
  },

  async verifyOtp(email, otp, purpose): Promise<VerifyOtpResult> {
    await delay(400);
    const key = email.trim().toLowerCase();
    const record = otps.get(otpKey(key, purpose));
    if (!record) {
      throw new ApiError('OTP_INVALID', 'The code is incorrect.', 400);
    }
    if (Date.now() > record.expiresAt) {
      otps.delete(otpKey(key, purpose));
      throw new ApiError('OTP_EXPIRED', 'The code has expired.', 400);
    }
    record.attempts += 1;
    if (record.attempts > OTP_MAX_ATTEMPTS) {
      otps.delete(otpKey(key, purpose));
      throw new ApiError('TOO_MANY_ATTEMPTS', 'Too many attempts.', 429);
    }
    if (record.code !== otp) {
      throw new ApiError('OTP_INVALID', 'The code is incorrect.', 400);
    }
    otps.delete(otpKey(key, purpose));
    lastOtpHint.delete(key);

    const stored = findUserByEmail(key);
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }

    if (purpose === 'signup') {
      stored.user = { ...stored.user, emailVerified: true };
      const tokens = issueTokens(stored.user);
      return {
        kind: 'session',
        session: { user: stored.user, tokens },
      };
    }

    if (purpose === 'delete') {
      const deletionToken = `dev_delete_${Date.now()}_${Math.random().toString(36).slice(2)}`;
      deletionTokens.set(deletionToken, {
        userId: stored.user.id,
        expiresAt: Date.now() + OTP_TTL_MS,
      });
      return { kind: 'delete', deletionToken };
    }

    const resetToken = `dev_reset_${Date.now()}_${Math.random().toString(36).slice(2)}`;
    resetTokens.set(resetToken, { email: key, expiresAt: Date.now() + OTP_TTL_MS });
    return { kind: 'reset', resetToken };
  },

  async resendOtp(email, purpose) {
    await delay(300);
    const key = email.trim().toLowerCase();
    const existing = otps.get(otpKey(key, purpose));
    if (existing && Date.now() - existing.lastSentAt < RESEND_COOLDOWN_MS) {
      throw new ApiError('RESEND_TOO_FAST', 'Please wait before resending.', 429);
    }
    const stored = findUserByEmail(key);
    if (!stored && (purpose === 'reset' || purpose === 'delete')) {
      return;
    }
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }
    issueOtp(key, purpose);
  },

  async forgotPassword(email) {
    await delay(400);
    const key = email.trim().toLowerCase();
    const stored = findUserByEmail(key);
    if (!stored) {
      return;
    }
    issueOtp(key, 'reset');
  },

  async login(email, password): Promise<AuthSession> {
    await delay();
    const stored = findUserByEmail(email);
    if (!stored || stored.password !== password) {
      throw new ApiError('INVALID_CREDENTIALS', 'Email or password is incorrect.', 401);
    }
    if (!stored.user.emailVerified) {
      throw new ApiError('EMAIL_NOT_VERIFIED', 'Please verify your email first.', 403);
    }
    const tokens = issueTokens(stored.user);
    return { user: stored.user, tokens };
  },

  async refresh(refreshToken): Promise<TokenPair> {
    await delay(250);
    const record = refreshTokens.get(refreshToken);
    if (!record || Date.now() > record.expiresAt) {
      refreshTokens.delete(refreshToken);
      throw new ApiError('REFRESH_INVALID', 'Session expired.', 401);
    }
    const stored = findByUserId(record.userId);
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }
    refreshTokens.delete(refreshToken);
    return issueTokens(stored.user);
  },

  async logout(refreshToken) {
    const record = refreshTokens.get(refreshToken);
    // Khớp backend: chặn sign-out trên WEB khi tài khoản < 7 ngày.
    // Mobile (ios/android) unrestricted. Xem service_auth /auth/logout.
    if (record && Platform.OS === 'web') {
      const stored = findByUserId(record.userId);
      const age = Date.now() - (stored?.createdAt ?? 0);
      if (stored && age < SIGN_OUT_COOLDOWN_MS) {
        throw new ApiError(
          'SIGN_OUT_RESTRICTED',
          'Sign-out is not allowed until 7 days after account creation.',
          403,
        );
      }
    }
    refreshTokens.delete(refreshToken);
  },

  async resetPassword(resetToken, newPassword) {
    await delay(400);
    const record = resetTokens.get(resetToken);
    if (!record || Date.now() > record.expiresAt) {
      throw new ApiError('RESET_TOKEN_INVALID', 'Reset session expired.', 401);
    }
    const stored = findUserByEmail(record.email);
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }
    stored.password = newPassword;
    resetTokens.delete(resetToken);
  },

  async me(accessToken): Promise<User> {
    const userId = sessions.get(accessToken);
    if (!userId) {
      throw new ApiError('UNAUTHORIZED', 'Invalid access token.', 401);
    }
    const stored = findByUserId(userId);
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }
    return stored.user;
  },

  async requestDeletionCode(accessToken) {
    const userId = sessions.get(accessToken);
    const stored = userId ? findByUserId(userId) : undefined;
    if (!stored) {
      throw new ApiError('UNAUTHORIZED', 'Please sign in to continue.', 401);
    }
    issueOtp(stored.user.email, 'delete');
  },

  async deleteAccount(accessToken, deletionToken) {
    const userId = sessions.get(accessToken);
    const token = deletionTokens.get(deletionToken);
    if (!userId || !token || token.userId !== userId || Date.now() > token.expiresAt) {
      throw new ApiError('DELETE_TOKEN_INVALID', 'Deletion confirmation expired.', 400);
    }
    const stored = findByUserId(userId);
    if (!stored) {
      throw new ApiError('UNKNOWN', 'Account not found.', 404);
    }
    users.delete(stored.user.email.toLowerCase());
    deletionTokens.delete(deletionToken);
    for (const [key, value] of sessions) {
      if (value === userId) sessions.delete(key);
    }
    for (const [key, value] of refreshTokens) {
      if (value.userId === userId) refreshTokens.delete(key);
    }
  },

  async updateProfile() {
    throw new ApiError(
      'LIVE_ACCOUNT_REQUIRED',
      'Profile updates require a live account so changes can be saved on the server.',
      400,
    );
  },

  async uploadAvatar() {
    throw new ApiError(
      'LIVE_ACCOUNT_REQUIRED',
      'Profile photo uploads require a live account so the photo can be saved for admin review.',
      400,
    );
  },
};

export function getDevOtpHint(email: string): string | null {
  return lastOtpHint.get(email.trim().toLowerCase()) ?? null;
}
