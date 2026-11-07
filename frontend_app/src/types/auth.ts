export type Role = 'CITIZEN' | 'SCIENCE_MOD' | 'COMMUNITY_MGR' | 'SUPER_ADMIN';

export type OtpPurpose = 'signup' | 'reset' | 'delete';

export interface User {
  id: string;
  email: string;
  displayName: string;
  role: Role;
  emailVerified: boolean;
  avatarUrl?: string | null;
  phone?: string | null;
  location?: string | null;
}

export interface TokenPair {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
}

export interface AuthSession {
  user: User;
  tokens: TokenPair;
}

export type VerifyOtpResult =
  | { kind: 'session'; session: AuthSession }
  | { kind: 'reset'; resetToken: string }
  | { kind: 'delete'; deletionToken: string };

export interface ApiErrorBody {
  code: string;
  message: string;
}

export class ApiError extends Error {
  code: string;
  status?: number;

  constructor(code: string, message: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

// Khớp contract mã lỗi của service_auth (app/core/errors.py).
export const AUTH_ERROR_MESSAGES: Record<string, string> = {
  SSO_NOT_CONFIGURED: 'This sign-in provider is not available yet. Please use email.',
  SSO_ACCOUNT_EXISTS: 'This email already has a Wildnote account. Use your original sign-in method.',
  SSO_EMAIL_REQUIRED: 'Allow email access in Google/Facebook or sign up with your email address.',
  SSO_INVALID_IDENTITY: 'Google/Facebook could not verify your sign-in. Please try again.',
  SSO_PROVIDER_UNAVAILABLE: 'Google/Facebook is temporarily unavailable. Please try again.',
  SSO_INVALID_STATE: 'Your sign-in session expired. Please try again.',
  SSO_INVALID_CODE: 'Your sign-in code expired or was already used. Please try again.',
  SSO_INVALID_REDIRECT: 'Social sign-in is not configured for this app address yet.',
  INVALID_CREDENTIALS: 'Email or password is incorrect.',
  EMAIL_TAKEN: 'This email is already registered.',
  EMAIL_NOT_VERIFIED: 'Please verify your email first.',
  ACCOUNT_DISABLED: 'This account has been disabled. Please contact support.',
  OTP_EXPIRED: 'The code has expired. Please request a new one.',
  OTP_INVALID: 'The code is incorrect. Please try again.',
  TOO_MANY_ATTEMPTS: 'Too many attempts. Please request a new code.',
  RESEND_TOO_FAST: 'Please wait before requesting another code.',
  RESET_TOKEN_INVALID: 'This reset session has expired. Please start again.',
  DELETE_TOKEN_INVALID: 'The deletion confirmation expired. Please request a new code.',
  REFRESH_INVALID: 'Your session has expired. Please sign in again.',
  UNAUTHORIZED: 'Please sign in to continue.',
  FORBIDDEN: 'You do not have permission to do that.',
  // Quy tắc chỉ áp trên web (xem service_auth /auth/logout).
  SIGN_OUT_RESTRICTED:
    'Sign-out is not allowed until 7 days after account creation.',
  VALIDATION_ERROR: 'Please check your input and try again.',
  PASSWORD_TOO_WEAK:
    'Password must be at least 8 characters and contain both a letter and a number.',
  NETWORK_ERROR: 'Cannot reach the server. Check your connection.',
  UNKNOWN: 'Something went wrong. Please try again.',
};

export function messageForError(error: unknown): string {
  if (error instanceof ApiError) {
    return AUTH_ERROR_MESSAGES[error.code] ?? error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return AUTH_ERROR_MESSAGES.UNKNOWN;
}
