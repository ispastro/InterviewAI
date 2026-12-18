'use client';

import { useState, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { Loader2 } from 'lucide-react';
import { useUserStore } from '@/stores/userStore';
import { authService } from '@/services/auth.service';
import { AuthCard, Field, Notice, SubmitButton, authLink } from '@/components/auth/AuthCard';
import { EarlyAccess } from '@/components/auth/EarlyAccess';
import { config } from '@/lib/config';

function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const { login } = useUserStore();
  const router = useRouter();
  const justRegistered = useSearchParams().get('registered') === 'true';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const user = await authService.login(email, password);
      login(user);
      router.push('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthCard
      title="Welcome back"
      subtitle={
        <>
          New to InterviewMe?{' '}
          <Link href="/register" className={authLink}>
            Create an account
          </Link>
        </>
      }
    >
      {justRegistered && !error && <Notice tone="success">Account created. Sign in to continue.</Notice>}
      {error && <Notice tone="error">{error}</Notice>}

      <form className="space-y-5" onSubmit={handleSubmit}>
        <Field
          id="email"
          label="Work email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@company.com"
        />
        <Field
          id="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Your password"
        />
        <div className="pt-1">
          <SubmitButton loading={isLoading} loadingText="Signing in">
            Sign in
          </SubmitButton>
        </div>
      </form>
    </AuthCard>
  );
}

export default function LoginPage() {
  if (!config.ACCOUNTS_OPEN) return <EarlyAccess />;
  return (
    <Suspense fallback={<Loader2 className="h-8 w-8 animate-spin text-brand-text" aria-label="Loading" />}>
      <LoginForm />
    </Suspense>
  );
}
