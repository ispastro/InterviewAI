'use client';

import { useEffect, useRef, useState } from 'react';
import { Star } from 'lucide-react';
import { GITHUB_REPO, formatStars } from '@/lib/github';
import { GitHubMark } from './icons';

const POLL_MS = 30_000;

/**
 * Keeps the star count current while the page is open. It asks GitHub every
 * 30 seconds, only while the tab is visible, and sends the last ETag: an
 * unchanged answer comes back as 304, which GitHub does not count against the
 * free rate limit.
 */
function useLiveStars(initial: number | null) {
  const [stars, setStars] = useState(initial);
  const etag = useRef<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function check() {
      if (document.visibilityState !== 'visible') return;
      try {
        const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}`, {
          headers: {
            Accept: 'application/vnd.github+json',
            ...(etag.current ? { 'If-None-Match': etag.current } : {}),
          },
          cache: 'no-store',
        });
        if (res.status === 304 || !res.ok) return;
        etag.current = res.headers.get('etag');
        const data: { stargazers_count?: unknown } = await res.json();
        if (!cancelled && typeof data.stargazers_count === 'number') setStars(data.stargazers_count);
      } catch {
        // Offline or blocked: keep showing the last known count.
      }
    }

    check();
    const timer = setInterval(check, POLL_MS);
    document.addEventListener('visibilitychange', check);
    return () => {
      cancelled = true;
      clearInterval(timer);
      document.removeEventListener('visibilitychange', check);
    };
  }, []);

  return stars;
}

export function GitHubStars({ initial }: { initial: number | null }) {
  const stars = useLiveStars(initial);
  return (
    <span className="inline-flex items-center gap-2">
      <GitHubMark className="h-5 w-5" />
      {stars !== null && (
        <span className="hidden items-center gap-1 text-xs font-semibold tabular-nums sm:inline-flex">
          <Star aria-hidden className="h-3.5 w-3.5 fill-amber-200 text-amber-600" />
          {formatStars(stars)}
          <span className="sr-only"> stars</span>
        </span>
      )}
    </span>
  );
}
