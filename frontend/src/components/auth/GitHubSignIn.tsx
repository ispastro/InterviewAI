import { GitHubMark } from '@/components/landing/icons';
import { focusRing } from '@/components/landing/ui';
import { config } from '@/lib/config';

/** What each ?error= code from the backend means, in plain words. */
const ERRORS: Record<string, string> = {
  github_denied: 'You cancelled on GitHub. Try again whenever you’re ready.',
  github_state: 'That sign-in took too long or was opened in another tab. Please try again.',
  github_code: 'That sign-in link expired. Please try again.',
  github_email: 'Your GitHub account has no verified email. Verify one on GitHub, then try again.',
  github_conflict: 'That email is already linked to a different GitHub account.',
  github_retry: 'Something clashed while signing in. Please try again.',
  github_unavailable: 'GitHub sign-in isn’t available right now. Please try again in a minute.',
  account_disabled: 'This account has been deactivated.',
};

export function signInErrorMessage(code: string | null): string | null {
  if (!code) return null;
  return ERRORS[code] ?? 'Sign-in didn’t work. Please try again.';
}

/** Sends the browser to the backend, which takes it on to GitHub. */
export function GitHubSignInButton({ next }: { next?: string | null }) {
  const params = next ? `?${new URLSearchParams({ next })}` : '';
  return (
    <a
      href={`${config.API_BASE_URL}/api/auth/github/login${params}`}
      className={`flex h-12 w-full items-center justify-center gap-3 rounded-xl bg-brand-deep text-[15px] font-semibold text-white transition duration-200 hover:bg-brand-deeper active:scale-[0.99] ${focusRing}`}
    >
      <GitHubMark className="h-5 w-5" />
      Continue with GitHub
    </a>
  );
}

export function GitHubPrivacyNote() {
  return (
    <p className="mt-4 text-center text-[13px] leading-relaxed text-slate-600 [text-wrap:balance]">
      We only read your name and email. No access to your repositories.
    </p>
  );
}
