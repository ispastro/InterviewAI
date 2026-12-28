'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import { AuthCard, Notice, authLink } from '@/components/auth/AuthCard';
import { authService } from '@/services/auth.service';
import { config } from '@/lib/config';
import { safeNext } from '@/lib/session';

/**
 * GitHub sends people back here (through the backend) with a one-minute,
 * single-use code in the URL fragment. Swap it for a session, take the code out
 * of the address bar, and go on.
 */
export default function AuthCallbackPage() {
  const router = useRouter();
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
          signal: AbortSignal.timeout(20_000),
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ code }),
        });
        if (!response.ok) throw new Error(response.status === 401 ? 'rejected' : 'connection');
        const { access_token } = (await response.json()) as { access_token: string };
        if (typeof access_token !== 'string' || !access_token) throw new Error('missing token');
        authService.setToken(access_token);
        router.replace(next);
      } catch (error) {
        setError(error instanceof Error && ['missing', 'rejected'].includes(error.message)
          ? 'This sign-in link has expired or was already used. Please sign in again.'
          : 'We couldn’t complete sign-in. Check your connection and try again.');
      }
    }

    void finish();
  }, [router]);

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
