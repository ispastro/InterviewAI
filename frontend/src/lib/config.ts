export const config = {
  API_BASE_URL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  WS_BASE_URL: process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000',
  JWT_STORAGE_KEY: 'interviewme_token',
  REFRESH_TOKEN_KEY: 'interviewme_refresh_token',
  // Sign-up and sign-in open once a deployment is given an API to talk to
  // (NEXT_PUBLIC_API_URL). Until then the site shows an early-access note.
  ACCOUNTS_OPEN: Boolean(process.env.NEXT_PUBLIC_API_URL) || process.env.NODE_ENV === 'development',
} as const;
