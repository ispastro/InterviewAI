'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { authService } from '@/services/auth.service';
import { AuthCard, Field, Notice, SubmitButton, authLink } from '@/components/auth/AuthCard';
import { EarlyAccess } from '@/components/auth/EarlyAccess';
import { config } from '@/lib/config';

export default function RegisterPage() {
  return config.ACCOUNTS_OPEN ? <RegisterForm /> : <EarlyAccess />;
}

function RegisterForm() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!name || !email || !password) {
      setError('Please fill in all fields.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (!acceptTerms) {
      setError('Please accept the terms and privacy policy.');
      return;
    }

    setIsLoading(true);
    try {
      await authService.register(name, email, password);
      router.push('/login?registered=true');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthCard
      title="Create your account"
      subtitle={
        <>
          Already have one?{' '}
          <Link href="/login" className={authLink}>
            Sign in
          </Link>
        </>
      }
    >
      {error && <Notice tone="error">{error}</Notice>}

      <form className="space-y-5" onSubmit={handleSubmit}>
        <Field
          id="name"
          label="Full name"
          autoComplete="name"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Jane Doe"
        />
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
        <div className="grid gap-5 sm:grid-cols-2">
          <Field
            id="password"
            label="Password"
            type="password"
            autoComplete="new-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Create one"
          />
          <Field
            id="confirm-password"
            label="Confirm"
            type="password"
            autoComplete="new-password"
            required
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Repeat it"
          />
        </div>

        <label htmlFor="terms" className="flex cursor-pointer items-start gap-3 text-sm text-slate-600">
          <input
            id="terms"
            type="checkbox"
            checked={acceptTerms}
            onChange={(e) => setAcceptTerms(e.target.checked)}
            className="mt-0.5 h-4 w-4 shrink-0 cursor-pointer rounded border-slate-300 accent-[#0E4F5C]"
          />
          <span>I agree to the Terms and Privacy Policy.</span>
        </label>

        <div className="pt-1">
          <SubmitButton loading={isLoading} loadingText="Creating account">
            Create account
          </SubmitButton>
        </div>
      </form>
    </AuthCard>
  );
}
