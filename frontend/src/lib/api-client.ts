import { config } from './config';
import { ApiError } from './errors';

type ErrorBody = { message?: unknown; detail?: unknown } | string | null;

/** Pull a readable message out of the backend's error JSON ({error, message, detail?}). */
function extractErrorMessage(error: ErrorBody): string {
  if (!error) return 'Request failed';
  if (typeof error === 'string') return error;
  if (typeof error.message === 'string') return error.message;
  if (typeof error.detail === 'string') return error.detail;
  if (Array.isArray(error.detail)) {
    return error.detail.map((item: { msg?: string }) => item?.msg || JSON.stringify(item)).join('; ');
  }
  return 'Request failed';
}

class ApiClient {
  private token: string | null = null;

  constructor(private baseURL: string) {
    if (typeof window !== 'undefined') {
      this.token = localStorage.getItem(config.JWT_STORAGE_KEY);
    }
  }

  private async send<T>(endpoint: string, init: RequestInit, json: boolean): Promise<T> {
    const headers: Record<string, string> = json ? { 'Content-Type': 'application/json' } : {};
    if (this.token) headers.Authorization = `Bearer ${this.token}`;

    const response = await fetch(`${this.baseURL}${endpoint}`, { ...init, headers });

    if (response.status === 401) {
      this.clearToken();
      if (typeof window !== 'undefined') {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
      }
      throw new ApiError(401, 'Your session has ended. Please sign in again.');
    }
    if (!response.ok) {
      const error = await response.json().catch(() => null);
      throw new ApiError(response.status, extractErrorMessage(error), error);
    }
    // 204 No Content (e.g. after a delete) has no body to parse.
    if (response.status === 204) return undefined as T;
    return response.json();
  }

  private sendJson<T>(method: string, endpoint: string, data?: unknown): Promise<T> {
    return this.send<T>(endpoint, { method, body: data === undefined ? undefined : JSON.stringify(data) }, true);
  }

  setToken(token: string) {
    this.token = token;
    if (typeof window !== 'undefined') localStorage.setItem(config.JWT_STORAGE_KEY, token);
  }

  clearToken() {
    this.token = null;
    if (typeof window !== 'undefined') {
      localStorage.removeItem(config.JWT_STORAGE_KEY);
      localStorage.removeItem(config.REFRESH_TOKEN_KEY);
    }
  }

  getToken(): string | null {
    return this.token;
  }

  get<T>(endpoint: string): Promise<T> {
    return this.sendJson<T>('GET', endpoint);
  }

  post<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.sendJson<T>('POST', endpoint, data);
  }

  patch<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.sendJson<T>('PATCH', endpoint, data);
  }

  delete<T>(endpoint: string): Promise<T> {
    return this.sendJson<T>('DELETE', endpoint);
  }

  uploadFile<T>(endpoint: string, file: File): Promise<T> {
    const body = new FormData();
    body.append('file', file);
    return this.send<T>(endpoint, { method: 'POST', body }, false);
  }
}

export const apiClient = new ApiClient(config.API_BASE_URL);
