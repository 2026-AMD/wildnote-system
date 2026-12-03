import { Platform } from 'react-native';

import {
  ApiError,
  AuthSession,
  OtpPurpose,
  TokenPair,
  User,
  VerifyOtpResult,
} from '../../types/auth';
import { createApiClient, extractApiError } from '../client';
import { AuthDriver, RegisterInput } from './types';

const baseURL =
  process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

const client = createApiClient(baseURL);

function withAbsoluteAvatarUrl<T extends { avatarUrl?: string | null }>(user: T): T {
  if (!user.avatarUrl || /^https?:\/\//i.test(user.avatarUrl) || user.avatarUrl.startsWith('data:')) {
    return user;
  }
  return { ...user, avatarUrl: new URL(user.avatarUrl, baseURL).toString() };
}

// Web build khai báo "web" để backend áp quy tắc sign-out cooldown;
// mobile (ios/android) luôn unrestricted. Đặt trong transport layer để
// interface AuthDriver.logout(refreshToken) giữ nguyên.
function currentPlatform(): 'web' | 'mobile' {
  return Platform.OS === 'web' ? 'web' : 'mobile';
}

async function request<T>(fn: () => Promise<{ data: T }>): Promise<T> {
  try {
    const { data } = await fn();
    return data;
  } catch (error) {
    const { code, message } = extractApiError(error);
    const status = (error as { response?: { status?: number } })?.response?.status;
    throw new ApiError(code, message, status);
  }
}

export const liveDriver: AuthDriver = {
  register(input: RegisterInput) {
    return request(() =>
      client.post<{ userId: string }>('/auth/register', {
        email: input.email.trim().toLowerCase(),
        password: input.password,
        displayName: input.displayName.trim(),
      }),
    );
  },

  async verifyOtp(email, otp, purpose: OtpPurpose) {
    const result = await request<VerifyOtpResult>(() =>
      client.post('/auth/verify-otp', {
        email: email.trim().toLowerCase(),
        otp,
        purpose,
      }),
    );
    if (result.kind === 'session') {
      return {
        ...result,
        session: {
          ...result.session,
          user: withAbsoluteAvatarUrl(result.session.user),
        },
      };
    }
    return result;
  },

  resendOtp(email, purpose) {
    return request(() =>
      client.post('/auth/resend-otp', {
        email: email.trim().toLowerCase(),
        purpose,
      }),
    );
  },

  forgotPassword(email) {
    return request(() =>
      client.post('/auth/forgot-password', {
        email: email.trim().toLowerCase(),
      }),
    );
  },

  async login(email, password) {
    const session = await request<AuthSession>(() =>
      client.post('/auth/login', {
        email: email.trim().toLowerCase(),
        password,
      }),
    );
    return { ...session, user: withAbsoluteAvatarUrl(session.user) };
  },

  refresh(refreshToken) {
    return request<TokenPair>(() =>
      client.post('/auth/refresh', { refreshToken }),
    );
  },

  logout(refreshToken) {
    return request(() =>
      client.post('/auth/logout', {
        refreshToken,
        platform: currentPlatform(),
      }),
    );
  },

  resetPassword(resetToken, newPassword) {
    return request(() =>
      client.post('/auth/reset-password', {
        resetToken,
        newPassword,
      }),
    );
  },

  me() {
    return request<User>(() => client.get('/auth/me')).then(withAbsoluteAvatarUrl);
  },

  updateProfile(displayName, avatarUrl, phone, location) {
    return request<User>(() =>
      client.patch('/auth/me', { displayName, avatarUrl, phone, location }),
    ).then(withAbsoluteAvatarUrl);
  },

  requestDeletionCode() {
    return request(() => client.post('/auth/me/delete-code'));
  },

  deleteAccount(_accessToken, deletionToken) {
    return request(() => client.delete('/auth/me', { data: { deletionToken } }));
  },

  async uploadAvatar(uri) {
    let dataUrl = uri;
    if (!uri.startsWith('data:')) {
      const response = await fetch(uri);
      if (!response.ok) throw new ApiError('UPLOAD_FAILED', 'Could not read the selected profile photo.');
      const blob = await response.blob();
      dataUrl = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onloadend = () => {
          if (typeof reader.result === 'string') resolve(reader.result);
          else reject(new ApiError('UPLOAD_FAILED', 'Could not encode profile photo.'));
        };
        reader.onerror = () => reject(new ApiError('UPLOAD_FAILED', 'Could not encode profile photo.'));
        reader.readAsDataURL(blob);
      });
    }
    const result = await request<{ avatarUrl: string }>(() =>
      client.post('/auth/me/avatar/base64', { dataUrl }),
    );
    if (result.avatarUrl.startsWith('data:') || /^https?:\/\//i.test(result.avatarUrl)) {
      return result.avatarUrl;
    }
    return new URL(result.avatarUrl, baseURL).toString();
  },
};
