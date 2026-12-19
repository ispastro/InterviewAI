import type { ReactNode } from 'react';
import { Manrope } from 'next/font/google';
import { AppShell } from '@/components/app/AppShell';

const manrope = Manrope({ subsets: ['latin'], display: 'swap', variable: '--font-manrope' });

/** Everything behind sign-in: the plans, the AI key and each plan's page. */
export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <div className={`${manrope.variable} min-h-screen bg-brand-surface font-display text-brand-ink antialiased`}>
      <AppShell>{children}</AppShell>
    </div>
  );
}
