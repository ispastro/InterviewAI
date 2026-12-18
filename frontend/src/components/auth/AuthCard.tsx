'use client';

import { useState, type InputHTMLAttributes, type ReactNode } from 'react';
import { AlertCircle, ArrowRight, CheckCircle2, Eye, EyeOff, Loader2 } from 'lucide-react';
import { focusRing } from '@/components/landing/ui';

export function AuthCard({ title, subtitle, children }: { title: string; subtitle: ReactNode; children: ReactNode }) {
  return (
    <div className="w-full max-w-[440px]">
      <div className="rounded-[28px] bg-white/85 p-7 shadow-[0_40px_90px_-40px_rgba(8,54,64,0.45)] ring-1 ring-brand-line backdrop-blur-xl sm:p-9">
        <h1 className="text-[2rem] font-bold leading-tight tracking-[-0.035em] text-brand-ink">{title}</h1>
        <p className="mt-2 text-[15px] text-slate-600">{subtitle}</p>
        <div className="mt-8">{children}</div>
      </div>
      <p className="mt-6 text-center font-mono text-[11px] uppercase tracking-[0.18em] text-brand-deep/70">
        Free while in beta · No credit card
      </p>
    </div>
  );
}

type FieldProps = InputHTMLAttributes<HTMLInputElement> & { id: string; label: string; aside?: ReactNode };

/** Labelled input. Password fields get a show/hide toggle. */
export function Field({ id, label, aside, type = 'text', ...props }: FieldProps) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === 'password';
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <label htmlFor={id} className="text-sm font-semibold text-brand-ink">
          {label}
        </label>
        {aside}
      </div>
      <div className="relative">
        <input
          id={id}
          type={isPassword && visible ? 'text' : type}
          className={`block h-12 w-full rounded-xl bg-white px-4 text-[15px] text-brand-ink shadow-[0_1px_2px_rgba(11,26,30,0.04)] ring-1 ring-brand-line transition placeholder:text-slate-400 hover:ring-slate-300 focus:outline-none focus:ring-2 focus:ring-brand ${
            isPassword ? 'pr-12' : ''
          }`}
          {...props}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? 'Hide password' : 'Show password'}
            aria-pressed={visible}
            className={`absolute right-1 top-1/2 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition-colors hover:text-brand-deep ${focusRing}`}
          >
            {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        )}
      </div>
    </div>
  );
}

export function SubmitButton({ loading, children, loadingText }: { loading: boolean; children: ReactNode; loadingText: string }) {
  return (
    <button
      type="submit"
      disabled={loading}
      className={`group relative flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand-deep text-[15px] font-semibold text-white shadow-[0_14px_30px_-14px_rgba(14,79,92,0.8)] transition duration-200 hover:bg-brand-deeper active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-70 ${focusRing}`}
    >
      {loading ? (
        <>
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
          {loadingText}
        </>
      ) : (
        <>
          {children}
          <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden />
        </>
      )}
    </button>
  );
}

export function Notice({ tone, children }: { tone: 'error' | 'success'; children: ReactNode }) {
  const error = tone === 'error';
  const Icon = error ? AlertCircle : CheckCircle2;
  return (
    <div
      role={error ? 'alert' : 'status'}
      className={`mb-6 flex items-start gap-2.5 rounded-xl px-4 py-3 text-sm ring-1 ${
        error ? 'bg-red-50 text-red-700 ring-red-200' : 'bg-brand-mist text-brand-deep ring-brand-line'
      }`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      {children}
    </div>
  );
}

export const authLink = `rounded font-semibold text-brand-text underline-offset-4 hover:underline ${focusRing}`;
