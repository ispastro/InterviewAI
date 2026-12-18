import type { ReactNode } from 'react';
import Link from 'next/link';
import { Manrope } from 'next/font/google';
import { ArrowLeft } from 'lucide-react';
import { Logo, focusRing } from '@/components/landing/ui';

const manrope = Manrope({ subsets: ['latin'], display: 'swap', variable: '--font-manrope' });

/** Shared frame for sign-in and sign-up: the landing page's palette, type and backdrop. */
export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div
      className={`landing ${manrope.variable} relative isolate flex min-h-screen flex-col overflow-hidden bg-brand-surface font-display text-brand-ink antialiased`}
    >
      {/* Backdrop: a faint grid, two soft glows and the landing page's teal band rising from the bottom. */}
      <div aria-hidden className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute inset-0 bg-[linear-gradient(to_right,rgba(14,79,92,0.06)_1px,transparent_1px),linear-gradient(to_bottom,rgba(14,79,92,0.06)_1px,transparent_1px)] bg-[size:56px_56px] [mask-image:radial-gradient(ellipse_70%_60%_at_50%_30%,#000_30%,transparent_75%)]" />
        <div className="absolute -top-40 left-1/2 h-[520px] w-[820px] -translate-x-1/2 rounded-full bg-[radial-gradient(closest-side,rgba(61,214,208,0.28),transparent)]" />
        <div className="absolute inset-x-0 bottom-0 h-[45vh] bg-[linear-gradient(180deg,transparent_0%,#E3F6F3_40%,#9EE3DD_80%,#5CC8C0_100%)] opacity-70" />
        <div className="absolute inset-x-0 bottom-0 h-[45vh] bg-[repeating-linear-gradient(118deg,rgba(255,255,255,0.22)_0px,rgba(255,255,255,0.22)_1px,transparent_1px,transparent_22px)] [mask-image:linear-gradient(180deg,transparent,#000)]" />
      </div>

      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 sm:px-6">
        <Link href="/" aria-label="InterviewMe home" className={`rounded-lg ${focusRing}`}>
          <Logo />
        </Link>
        <Link
          href="/"
          className={`group inline-flex min-h-[44px] items-center gap-2 rounded-lg px-3 text-sm font-medium text-slate-600 transition-colors hover:text-brand-deep ${focusRing}`}
        >
          <ArrowLeft className="h-4 w-4 transition-transform duration-200 group-hover:-translate-x-0.5" aria-hidden />
          Back to site
        </Link>
      </header>

      <main className="flex flex-1 items-center justify-center px-5 pb-16 pt-4 sm:px-6">{children}</main>
    </div>
  );
}
