import axios from 'axios';
import type { AxiosInstance } from 'axios';

// Bearer-token axios client for the admin app.
// Same interceptor shape as the mobile app (frontend_app/src/api/client.ts).

let authToken: string | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

const baseURL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export const client: AxiosInstance = axios.create({
  baseURL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

client.interceptors.request.use((config) => {
  if (authToken) {
    config.headers.Authorization = `Bearer ${authToken}`;
  }
  return config;
});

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

export function extractApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data as
      | { code?: string; message?: string; detail?: string | { msg?: string }[] }
      | undefined;
    if (!error.response) {
      return new ApiError('NETWORK_ERROR', 'Cannot reach the server.');
    }
    const detail = Array.isArray(body?.detail)
      ? body.detail.map((item) => item.msg).filter(Boolean).join('; ')
      : body?.detail;
    return new ApiError(
      body?.code ?? 'UNKNOWN',
      body?.message ?? detail ?? 'Something went wrong.',
      error.response.status,
    );
  }
  if (error instanceof Error) {
    return new ApiError('UNKNOWN', error.message);
  }
  return new ApiError('UNKNOWN', 'Something went wrong.');
}
