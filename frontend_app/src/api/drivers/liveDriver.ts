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

// Contract với service_auth (xem README nhóm / plan API):
// POST /auth/register, /auth/verify-otp, /auth/resend-otp, /auth/login,
// POST /auth/refresh, /auth/logout, /auth/reset-password, GET /auth/me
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

  verifyOtp(email, otp, purpose: OtpPurpose) {
    return request<VerifyOtpResult>(() =>
      client.post('/auth/verify-otp', {
        email: email.trim().toLowerCase(),
        otp,
        purpose,
      }),
    );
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

  login(email, password) {
    return request<AuthSession>(() =>
      client.post('/auth/login', {
        email: email.trim().toLowerCase(),
        password,
      }),
    );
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
    return request<User>(() => client.get('/auth/me'));
  },
};
