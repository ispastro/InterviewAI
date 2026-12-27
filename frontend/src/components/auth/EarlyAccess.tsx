import { ArrowUpRight } from 'lucide-react';
import { DemoButton } from '@/components/landing/DemoButton';
import { GitHubMark } from '@/components/landing/icons';
import { focusRing } from '@/components/landing/ui';
import { GITHUB_URL } from '@/lib/github';
import { AuthCard } from './AuthCard';

export function EarlyAccess() {
  return (
    <AuthCard
      title="Accounts open soon"
      subtitle="While you wait, listen to a sample interview. No account or API key needed."
    >
      <DemoButton primary />
      <a
        href={GITHUB_URL}
        target="_blank"
        rel="noopener noreferrer"
        className={`mt-3 inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-semibold text-slate-600 hover:text-brand-deep ${focusRing}`}
      >
        <GitHubMark className="h-4 w-4 shrink-0" />
        Follow progress on GitHub
        <ArrowUpRight size={15} aria-hidden />
      </a>
    </AuthCard>
  );
}
