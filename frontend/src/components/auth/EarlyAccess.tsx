import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';
import { GitHubMark } from '@/components/landing/icons';
import { focusRing } from '@/components/landing/ui';
import { AuthCard } from '@/components/auth/AuthCard';

/** Shown in place of sign-in and sign-up while accounts are not open yet. */
export function EarlyAccess() {
  return (
    <AuthCard
      title="Opening soon"
      subtitle="InterviewMe is in early access. Accounts open shortly; until then, follow along on GitHub."
    >
      <div className="flex flex-col gap-3">
        <a
          href="https://github.com/ispastro/InterviewAI"
          target="_blank"
          rel="noreferrer"
          className={`inline-flex min-h-[48px] items-center justify-center gap-2.5 rounded-xl bg-brand-ink px-5 text-sm font-semibold text-white transition duration-200 hover:bg-brand-deep active:scale-[0.98] ${focusRing}`}
        >
          <GitHubMark className="h-4 w-4" />
          Star it on GitHub
        </a>
        <Link
          href="/"
          className={`inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-5 text-sm font-semibold text-brand-ink transition duration-200 hover:border-brand hover:text-brand-deep ${focusRing}`}
        >
          <ArrowLeft className="h-4 w-4" aria-hidden />
          Back to the site
        </Link>
      </div>
    </AuthCard>
  );
}
