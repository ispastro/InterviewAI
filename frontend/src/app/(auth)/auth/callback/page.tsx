'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import { AuthCard, Notice, authLink } from '@/components/auth/AuthCard';
import { useAuth } from '@/contexts/AuthContext';
import { config } from '@/lib/config';

/** Only same-site paths, so a crafted link can't send people elsewhere after sign-in. */
function safeNext(value: string | null): string {
  if (!value || !value.startsWith('/') || value.startsWith('//') || value.includes('\\')) return '/dashboard';
  return value;
}

/**
 * GitHub sends people back here (through the backend) with a one-minute,
 * single-use code in the URL fragment. Swap it for a session, take the code out
 * of the address bar, and go on.
 */
export default function AuthCallbackPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    // The code works once, so never run this twice (React may re-run effects in development).
    if (started.current) return;
    started.current = true;

    async function finish() {
      const fragment = new URLSearchParams(window.location.hash.slice(1));
      const code = fragment.get('code');
      const next = safeNext(fragment.get('next'));
      window.history.replaceState(null, '', window.location.pathname);

      try {
        if (!code) throw new Error('missing');
        const response = await fetch(`${config.API_BASE_URL}/api/auth/github/exchange`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ code }),
        });
        if (!response.ok) throw new Error('rejected');
        const { access_token } = (await response.json()) as { access_token: string };
        await login(access_token);
        router.replace(next);
      } catch {
        setError('This sign-in link has expired or was already used. Please sign in again.');
      }
    }

    void finish();
  }, [login, router]);

  if (error) {
    return (
      <AuthCard title="Couldn’t sign you in" subtitle="Nothing was changed on your account.">
        <Notice tone="error">{error}</Notice>
        <Link href="/login" className={authLink}>
          Back to sign in
        </Link>
      </AuthCard>
    );
  }

  return (
    <div role="status" className="flex flex-col items-center gap-3 text-slate-600">
      <Loader2 className="h-8 w-8 animate-spin text-brand-text" aria-hidden />
      <p className="text-sm font-medium">Signing you in…</p>
    </div>
  );
}
