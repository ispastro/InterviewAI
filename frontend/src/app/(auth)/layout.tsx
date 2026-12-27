import type { ReactNode } from 'react';
import Link from 'next/link';
import { Manrope } from 'next/font/google';
import { ArrowLeft } from 'lucide-react';
import { Logo, focusRing } from '@/components/landing/ui';

const manrope = Manrope({ subsets: ['latin'], display: 'swap', variable: '--font-manrope' });

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className={`landing ${manrope.variable} relative isolate flex min-h-[100svh] flex-col overflow-hidden bg-white font-display text-brand-ink antialiased`}>
      <header className="flex items-center justify-between gap-3 px-5 py-4 sm:px-10 sm:py-6">
        <Link href="/" aria-label="InterviewMe home" className={`rounded-lg ${focusRing}`}>
          <Logo />
        </Link>
        <Link href="/" className={`inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium text-slate-600 hover:text-brand-deep ${focusRing}`}>
          <ArrowLeft size={16} aria-hidden /> Home
        </Link>
      </header>
      <main className="flex flex-1 items-center justify-center px-5 pb-32 pt-12 sm:pb-40">
        {children}
      </main>
      <div aria-hidden className="pointer-events-none absolute inset-x-0 bottom-0 -z-10 h-32 bg-gradient-to-t from-brand-mist to-transparent sm:h-48">
        <svg viewBox="0 0 1440 190" preserveAspectRatio="none" className="size-full text-brand/25">
          {Array.from({ length: 20 }, (_, i) => (
            <path
              key={i}
              d={`M-10 ${25 + i * 6} C260 ${-50 + i * 14} 410 ${245 - i * 5} 740 165 S1210 ${15 + i * 9} 1450 ${95 - i * 4}`}
              fill="none" stroke="currentColor" vectorEffect="non-scaling-stroke"
            />
          ))}
        </svg>
      </div>
    </div>
  );
}
