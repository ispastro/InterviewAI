import { AuthCard } from '@/components/auth/AuthCard';
import { EarlyAccess } from '@/components/auth/EarlyAccess';
import { GitHubPrivacyNote, GitHubSignInButton } from '@/components/auth/GitHubSignIn';
import { config } from '@/lib/config';

/** Signing up and signing in are the same step: the first GitHub sign-in creates the account. */
export default function RegisterPage() {
  if (!config.ACCOUNTS_OPEN) return <EarlyAccess />;
  return (
    <AuthCard title="Create your account" subtitle="One click with GitHub. No password to remember.">
      <GitHubSignInButton />
      <GitHubPrivacyNote />
    </AuthCard>
  );
}
