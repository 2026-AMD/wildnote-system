import {
  AuthSession,
  OtpPurpose,
  TokenPair,
  User,
  VerifyOtpResult,
} from '../../types/auth';

export interface RegisterInput {
  email: string;
  password: string;
  displayName: string;
}

export interface AuthDriver {
  register(input: RegisterInput): Promise<{ userId: string }>;
  verifyOtp(email: string, otp: string, purpose: OtpPurpose): Promise<VerifyOtpResult>;
  resendOtp(email: string, purpose: OtpPurpose): Promise<void>;
  forgotPassword(email: string): Promise<void>;
  login(email: string, password: string): Promise<AuthSession>;
  refresh(refreshToken: string): Promise<TokenPair>;
  logout(refreshToken: string): Promise<void>;
  resetPassword(resetToken: string, newPassword: string): Promise<void>;
  me(accessToken: string): Promise<User>;
  updateProfile(displayName: string, avatarUrl?: string, phone?: string, location?: string): Promise<User>;
  uploadAvatar(uri: string): Promise<string>;
  requestDeletionCode(accessToken: string): Promise<void>;
  deleteAccount(accessToken: string, deletionToken: string): Promise<void>;
}
