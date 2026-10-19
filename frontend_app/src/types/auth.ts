export type Role = 'CITIZEN' | 'SCIENCE_MOD' | 'COMMUNITY_MGR' | 'SUPER_ADMIN';

export type OtpPurpose = 'signup' | 'reset';

export interface User {
  id: string;
  email: string;
  displayName: string;
  role: Role;
  emailVerified: boolean;
}

export interface TokenPair {
  accessToken: string;
  refreshToken: string;
  /** seconds until access token expires */
  expiresIn: number;
}

export interface AuthSession {
  user: User;
  tokens: TokenPair;
}

export type VerifyOtpResult =
  | { kind: 'session'; session: AuthSession }
  | { kind: 'reset'; resetToken: string };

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

export const AUTH_ERROR_MESSAGES: Record<string, string> = {
  INVALID_CREDENTIALS: 'Email or password is incorrect.',
  EMAIL_TAKEN: 'This email is already registered.',
  EMAIL_NOT_VERIFIED: 'Please verify your email first.',
  OTP_EXPIRED: 'The code has expired. Please request a new one.',
  OTP_INVALID: 'The code is incorrect. Please try again.',
  TOO_MANY_ATTEMPTS: 'Too many attempts. Please request a new code.',
  RESEND_TOO_FAST: 'Please wait before requesting another code.',
  RESET_TOKEN_INVALID: 'This reset session has expired. Please start again.',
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
