'use client';

import { useEffect, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import { safeNext, useSessionToken } from '@/lib/session';

/**
 * Sign-in pages are for signed-out people: anyone with a session goes on to
 * `next` (or their plans). An expired session is cleared by the API client on
 * its first 401, so this cannot loop.
 */
export function SignedInRedirect({ next, children }: { next?: string | null; children: ReactNode }) {
  const router = useRouter();
  const token = useSessionToken();
  const target = safeNext(next);

  useEffect(() => {
    if (token) router.replace(target);
  }, [token, target, router]);

  if (token) return <Loader2 className="h-8 w-8 animate-spin text-brand-text" aria-label="Opening your dashboard" />;
  return <>{children}</>;
}
