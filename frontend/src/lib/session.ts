'use client';

import { useSyncExternalStore } from 'react';
import { config } from './config';

// The session token lives in localStorage, which only exists in the browser.
const subscribe = (onChange: () => void) => {
  window.addEventListener('storage', onChange);
  return () => window.removeEventListener('storage', onChange);
};
const readToken = () => localStorage.getItem(config.JWT_STORAGE_KEY) || null;

/** The session token: undefined during the server render, null when signed out. */
export function useSessionToken(): string | null | undefined {
  return useSyncExternalStore(subscribe, readToken, () => undefined);
}

/** Only same-site paths, so a crafted ?next= cannot send people to another site. */
export function safeNext(next: string | null | undefined, fallback = '/dashboard'): string {
  if (!next?.startsWith('/') || next.startsWith('//') || next.includes('\\') || /[\r\n\t]/.test(next)) return fallback;
  const path = new URL(next, 'https://interview.local').pathname;
  if (path.startsWith('//') || /^\/(login|register|auth\/callback)\/?$/.test(path)) return fallback;
  return next;
}
