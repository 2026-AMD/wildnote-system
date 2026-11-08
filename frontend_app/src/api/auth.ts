import {
  AuthSession,
  OtpPurpose,
  TokenPair,
  User,
  VerifyOtpResult,
} from '../types/auth';
import { authDriver, RegisterInput } from './drivers';

export function register(input: RegisterInput) {
  return authDriver.register(input);
}

export function verifyOtp(email: string, otp: string, purpose: OtpPurpose) {
  return authDriver.verifyOtp(email, otp, purpose);
}

export function resendOtp(email: string, purpose: OtpPurpose) {
  return authDriver.resendOtp(email, purpose);
}

export function forgotPassword(email: string) {
  return authDriver.forgotPassword(email);
}

export function login(email: string, password: string): Promise<AuthSession> {
  return authDriver.login(email, password);
}

export function refresh(refreshToken: string): Promise<TokenPair> {
  return authDriver.refresh(refreshToken);
}

export function logout(refreshToken: string): Promise<void> {
  return authDriver.logout(refreshToken);
}

export function resetPassword(resetToken: string, newPassword: string): Promise<void> {
  return authDriver.resetPassword(resetToken, newPassword);
}

export function me(accessToken: string): Promise<User> {
  return authDriver.me(accessToken);
}

export function updateProfile(displayName: string, avatarUrl?: string, phone?: string, location?: string): Promise<User> {
  return authDriver.updateProfile(displayName, avatarUrl, phone, location);
}

export function uploadAvatar(uri: string): Promise<string> {
  return authDriver.uploadAvatar(uri);
}

export function requestDeletionCode(accessToken: string): Promise<void> {
  return authDriver.requestDeletionCode(accessToken);
}

export function deleteAccount(accessToken: string, deletionToken: string): Promise<void> {
  return authDriver.deleteAccount(accessToken, deletionToken);
}
