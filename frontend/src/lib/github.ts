export const GITHUB_REPO = 'ispastro/InterviewAI';
export const GITHUB_URL = `https://github.com/${GITHUB_REPO}`;

/**
 * The repository's star count, fetched on the server and cached for an hour,
 * so visitors never call GitHub themselves and the free rate limit is never hit.
 * Returns null when GitHub can't be reached; the page then shows the icon alone.
 */
export async function getStarCount(): Promise<number | null> {
  try {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}`, {
      headers: { Accept: 'application/vnd.github+json' },
      next: { revalidate: 3600 },
    });
    if (!res.ok) return null;
    const data: { stargazers_count?: unknown } = await res.json();
    return typeof data.stargazers_count === 'number' ? data.stargazers_count : null;
  } catch {
    return null;
  }
}

/** 950 → "950", 1234 → "1.2k", 25300 → "25k". */
export function formatStars(n: number): string {
  if (n < 1000) return String(n);
  const k = n / 1000;
  return `${k < 10 ? k.toFixed(1).replace(/\.0$/, '') : Math.round(k)}k`;
}
