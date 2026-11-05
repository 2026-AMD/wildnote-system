import axios from 'axios';
import * as AuthSession from 'expo-auth-session';
import * as Crypto from 'expo-crypto';
import { useRef, useState } from 'react';

import { API_BASE } from '../api/base';
import { extractApiError } from '../api/client';
import { useAuthStore } from '../store/authStore';
import { ApiError, AuthSession as WildnoteSession } from '../types/auth';

export type SocialProvider = 'google' | 'facebook';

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
  const [request, , promptAsync] = AuthSession.useAuthRequest({
    clientId: 'wildnote-customer',
    redirectUri,
    responseType: AuthSession.ResponseType.Code,
    usePKCE: true,
    codeChallengeMethod: AuthSession.CodeChallengeMethod.S256,
    state,
  }, state ? { authorizationEndpoint: `${API_BASE}/auth/oauth/${provider}/authorize` } : null);

  async function signIn() {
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
      if (result.type !== 'success' || !result.params.code || !request.codeVerifier) {
        throw new ApiError('SSO_INVALID_CODE', 'Could not complete sign-in. Please try again.');
      }
      const { data } = await axios.post<WildnoteSession>(`${API_BASE}/auth/oauth/exchange`, {
        code: result.params.code, codeVerifier: request.codeVerifier, redirectUri,
      }, { timeout: 15000 });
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

  return { ready: !!request, signIn };
}
