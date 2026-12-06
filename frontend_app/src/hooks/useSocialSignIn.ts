import axios from 'axios';
import * as AuthSession from 'expo-auth-session';
import * as Crypto from 'expo-crypto';
import { useRef, useState } from 'react';
import { Platform } from 'react-native';

import { OAUTH_API_BASE, OAUTH_NGROK_SKIP_HEADERS } from '../api/base';
import { extractApiError } from '../api/client';
import { useAuthStore } from '../store/authStore';
import { ApiError, AuthSession as WildnoteSession } from '../types/auth';

export type SocialProvider = 'google' | 'facebook';

export function isSocialSignInSupported() {
  const redirectUri = AuthSession.makeRedirectUri({ scheme: 'wildnote', path: 'oauth/callback' });
  // Expo Go strips the custom scheme and returns an exp:// redirect; the backend
  // accepts both the app scheme and Expo Go redirects (/--/oauth/callback).
  return (
    Platform.OS === 'web' ||
    redirectUri.startsWith('wildnote:') ||
    redirectUri.startsWith('exp://') ||
    redirectUri.startsWith('exps://')
  );
}

function newState() {
  try {
    return Crypto.randomUUID().replace(/-/g, '');
  } catch {
    // Keep email sign-in usable on browsers without a secure crypto context.
    return '';
  }
}

// The backend owns provider credentials; the app only holds a temporary PKCE verifier.
export function useSocialSignIn(provider: SocialProvider) {
  const [state, setState] = useState(newState);
  const busy = useRef(false);
  const redirectUri = AuthSession.makeRedirectUri({ scheme: 'wildnote', path: 'oauth/callback' });
  const supported = isSocialSignInSupported();
  const [request, , promptAsync] = AuthSession.useAuthRequest({
    clientId: 'wildnote-customer',
    redirectUri,
    responseType: AuthSession.ResponseType.Code,
    usePKCE: true,
    codeChallengeMethod: AuthSession.CodeChallengeMethod.S256,
    state,
  }, state ? { authorizationEndpoint: `${OAUTH_API_BASE}/auth/oauth/${provider}/authorize` } : null);

  async function signIn() {
    if (!supported) {
      throw new ApiError('SSO_INVALID_REDIRECT', 'Social sign-in requires a Wildnote development build on mobile.');
    }
    if (!request || busy.current) return;
    busy.current = true;
    try {
      // Invoke from the button press, before any network await, to allow web popups.
      const result = await promptAsync();
      if (result.type === 'cancel' || result.type === 'dismiss') return;
      if (result.type === 'error') {
        const code = result.params?.error ?? 'SSO_INVALID_STATE';
        if (code === 'SSO_CANCELLED' || code === 'access_denied') return;
        throw new ApiError(code, 'Could not complete sign-in. Please try again.');
      }
      if (result.type === 'success' && result.params?.error) {
        if (result.params.error === 'SSO_CANCELLED' || result.params.error === 'access_denied') return;
        throw new ApiError(result.params.error, 'Could not complete sign-in. Please try again.');
      }
      if (result.type !== 'success' || !result.params.code || !request.codeVerifier) {
        throw new ApiError('SSO_INVALID_CODE', 'Could not complete sign-in. Please try again.');
      }
      const { data } = await axios.post<WildnoteSession>(`${OAUTH_API_BASE}/auth/oauth/exchange`, {
        code: result.params.code, codeVerifier: request.codeVerifier, redirectUri,
      }, { timeout: 15000, headers: { ...OAUTH_NGROK_SKIP_HEADERS } });
      await useAuthStore.getState().startSession(data);
    } catch (error) {
      if (error instanceof ApiError) throw error;
      const parsed = extractApiError(error);
      throw new ApiError(parsed.code, parsed.message);
    } finally {
      busy.current = false;
      setState(newState());
    }
  }

  return { ready: !!request && supported, supported, signIn };
}
