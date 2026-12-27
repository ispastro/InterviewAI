'use client';

import { Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import { AuthCard, Notice } from '@/components/auth/AuthCard';
import { EarlyAccess } from '@/components/auth/EarlyAccess';
import { SignedInRedirect } from '@/components/auth/SignedInRedirect';
import { GitHubPrivacyNote, GitHubSignInButton, signInErrorMessage } from '@/components/auth/GitHubSignIn';
import { config } from '@/lib/config';

function SignIn() {
  const params = useSearchParams();
  const error = signInErrorMessage(params.get('error'));

  return (
    <SignedInRedirect next={params.get('next')}>
      <AuthCard title="Sign in" subtitle="Continue your interview practice with GitHub.">
        {error && <Notice tone="error">{error}</Notice>}
        <GitHubSignInButton next={params.get('next')} />
        <GitHubPrivacyNote />
      </AuthCard>
    </SignedInRedirect>
  );
}

export default function LoginPage() {
  if (!config.ACCOUNTS_OPEN) return <EarlyAccess />;
  return (
    <Suspense fallback={<Loader2 className="h-8 w-8 animate-spin text-brand-text" aria-label="Loading" />}>
      <SignIn />
    </Suspense>
  );
}
