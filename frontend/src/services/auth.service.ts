import { apiClient } from '@/lib/api-client';
import type { User } from '@/types/backend';

/**
 * Signing in happens with GitHub: see /api/auth/github on the backend and the
 * /auth/callback page, which stores the exchanged session token.
 */
class AuthService {
  getCurrentUser(): Promise<User> {
    return apiClient.get<User>('/api/auth/me');
  }

  setToken(token: string): void {
    localStorage.removeItem('user-store');
    apiClient.setToken(token);
  }

  /** Forget the session and go back to the home page. */
  logout(): void {
    apiClient.clearToken();
    if (typeof window !== 'undefined') window.location.replace('/');
  }
}

export const authService = new AuthService();
