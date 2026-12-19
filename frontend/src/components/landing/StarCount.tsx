'use client';

import { useEffect, useRef, useState } from 'react';
import { animate, useReducedMotion } from 'framer-motion';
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

/**
 * Counts up to the target: from 0 when the page opens, then from the old value
 * whenever a new star arrives. With reduced motion it shows the number directly.
 */
function useCountUp(target: number) {
  const reduce = useReducedMotion();
  const [shown, setShown] = useState(0);
  const from = useRef(0);

  useEffect(() => {
    const start = from.current;
    from.current = target;
    const controls = animate(start, target, {
      duration: reduce ? 0 : Math.min(1.6, 0.6 + Math.abs(target - start) * 0.08),
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => setShown(Math.round(v)),
    });
    return () => controls.stop();
  }, [target, reduce]);

  return shown;
}

/**
 * The GitHub mark with the live star count in a gold badge on its top-right
 * corner. Each number rolls up into place like an odometer; when the count
 * reaches the latest value, a gleam sweeps across the badge (and again on hover).
 */
export function GitHubStars({ initial }: { initial: number | null }) {
  const stars = useLiveStars(initial);
  const target = stars ?? 0;
  const shown = useCountUp(target);
  const arrived = shown === target;

  return (
    <span className="relative inline-flex">
      <GitHubMark className="h-6 w-6 transition-transform duration-200 group-hover:scale-110" />
      <span
        aria-hidden
        className="absolute -right-3 -top-2.5 inline-flex h-[19px] min-w-[19px] items-center justify-center overflow-hidden rounded-full bg-gradient-to-b from-amber-200 via-amber-400 to-amber-500 px-1.5 text-[10px] font-extrabold leading-none tabular-nums text-amber-950 shadow-[0_2px_8px_-1px_rgba(217,119,6,0.55)] ring-2 ring-white transition-transform duration-200 group-hover:scale-110"
      >
        {/* Re-keying on each value replays the roll-up for every tick. */}
        <span key={shown} className="relative animate-star-tick motion-reduce:animate-none">
          {formatStars(shown)}
        </span>
        {arrived && (
          <span
            key={`shine-${target}`}
            className="pointer-events-none absolute inset-y-0 -left-full w-full animate-star-shine bg-gradient-to-r from-transparent via-white/80 to-transparent group-hover:animate-star-shine-hover motion-reduce:hidden"
          />
        )}
      </span>
      <span className="sr-only">{stars === null ? '' : `${stars} stars on GitHub`}</span>
    </span>
  );
}
