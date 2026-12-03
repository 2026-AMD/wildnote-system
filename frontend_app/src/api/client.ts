import axios, { AxiosInstance } from 'axios';

let authTokenProvider: () => string | null = () => null;
let unauthorizedHandler: (() => Promise<boolean>) | null = null;

export function setAuthTokenProvider(provider: () => string | null) {
  authTokenProvider = provider;
}

export function setUnauthorizedHandler(handler: (() => Promise<boolean>) | null) {
  unauthorizedHandler = handler;
}

export function createApiClient(baseURL: string): AxiosInstance {
  const client = axios.create({
    baseURL,
    timeout: 15000,
    headers: { 'Content-Type': 'application/json' },
  });

  client.interceptors.request.use((config) => {
    // Canh bao ngrok free (ERR_NGROK_6024) chan XHR browser -> phai skip.
    if (config.baseURL?.includes('ngrok')) {
      config.headers.set('ngrok-skip-browser-warning', '1');
    }
    const token = authTokenProvider();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  client.interceptors.response.use(
    (response) => response,
    async (error) => {
      const original = error.config as
        | (typeof error.config & { _retried?: boolean })
        | undefined;
      const url = original?.url ?? '';
      const isPublicAuth =
        /\/auth\/(login|register|refresh|logout|verify-otp|resend-otp|forgot-password|reset-password|oauth\/exchange)\b/.test(
          url,
        );
      if (
        error.response?.status === 401 &&
        original &&
        !original._retried &&
        !isPublicAuth &&
        unauthorizedHandler
      ) {
        original._retried = true;
        const refreshed = await unauthorizedHandler();
        if (refreshed) {
          const token = authTokenProvider();
          if (token) {
            if (original.headers && typeof (original.headers as { set?: unknown }).set === 'function') {
              (original.headers as { set: (k: string, v: string) => void }).set(
                'Authorization',
                `Bearer ${token}`,
              );
            } else {
              original.headers = { ...original.headers, Authorization: `Bearer ${token}` };
            }
          }
          return client(original);
        }
      }
      return Promise.reject(error);
    },
  );

  return client;
}

export function extractApiError(error: unknown): { code: string; message: string } {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data as { code?: string; message?: string } | undefined;
    if (body?.code) {
      return { code: body.code, message: body.message ?? body.code };
    }
    if (!error.response) {
      return { code: 'NETWORK_ERROR', message: 'Cannot reach the server.' };
    }
  }
  return { code: 'UNKNOWN', message: 'Something went wrong.' };
}
