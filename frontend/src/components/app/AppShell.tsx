'use client';

import { useEffect, useRef, useState, type ReactNode } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { KeyRound, LogOut, LayoutDashboard } from 'lucide-react';
import { QueryProvider } from '@/contexts/QueryProvider';
import { authService } from '@/services/auth.service';
import { useSessionToken } from '@/lib/session';
import { BrandMark } from '@/components/landing/icons';
import { Button, Spinner, focusRing } from './ui';

const NAV = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, match: (p: string) => p === '/dashboard' || p.startsWith('/plans') || p.startsWith('/interviews') },
  { href: '/keys', label: 'AI keys', icon: KeyRound, match: (p: string) => p.startsWith('/keys') },
];

export function AppShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const token = useSessionToken();

  // undefined = still on the server render; null = signed out.
  useEffect(() => {
    if (token === null) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [token, pathname, router]);

  if (!token) return <Spinner label="Opening your workspace" />;
  return (
    <QueryProvider key={token}>
      <Workspace pathname={pathname}>{children}</Workspace>
    </QueryProvider>
  );
}

export function useProfile() {
  return useQuery({ queryKey: ['me'], queryFn: () => authService.getCurrentUser() });
}

function Workspace({ children, pathname }: { children: ReactNode; pathname: string }) {
  const me = useProfile();

  if (me.isPending) return <Spinner label="Opening your workspace" />;
  if (me.isError && !me.data) {
    return (
      <main className="mx-auto max-w-md px-6 py-24 text-center">
        <h1 className="text-2xl font-bold">Couldn’t open your workspace</h1>
        <p role="alert" className="my-4 text-slate-600">Check your connection and try again.</p>
        <div className="flex justify-center gap-3">
          <Button onClick={() => me.refetch()} loading={me.isFetching}>Try again</Button>
          <Button variant="secondary" onClick={() => authService.logout()}>Sign out</Button>
        </div>
      </main>
    );
  }

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-brand-line bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-5xl items-center gap-2 px-3 sm:gap-6 sm:px-6">
          <Link href="/dashboard" aria-label="InterviewMe home" className={`rounded-lg ${focusRing}`}>
            <BrandMark className="h-8 w-8" />
          </Link>
          <nav aria-label="App" className="flex items-center gap-1">
            {NAV.map(({ href, label, icon: Icon, match }) => {
              const active = match(pathname);
              return (
                <Link
                  key={href}
                  href={href}
                  aria-current={active ? 'page' : undefined}
                  className={`inline-flex h-11 items-center gap-2 rounded-lg px-2 sm:px-3 text-sm font-semibold transition ${
                    active ? 'text-brand-deep' : 'text-slate-500 hover:text-brand-ink'
                  } ${focusRing}`}
                >
                  <Icon className="hidden h-4 w-4 sm:block" aria-hidden />
                  {label}
                </Link>
              );
            })}
          </nav>
          <div className="ml-auto">
            <UserMenu name={me.data.display_name} email={me.data.email} />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-5 pb-24 pt-10 sm:px-6">{children}</main>
    </>
  );
}

function UserMenu({ name, email }: { name: string; email: string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent | FocusEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent) {
        if (e.key !== 'Escape') return;
        ref.current?.querySelector('button')?.focus();
      } else if (ref.current?.contains(e.target as Node)) return;
      setOpen(false);
    };
    document.addEventListener('pointerdown', close);
    document.addEventListener('focusin', close);
    document.addEventListener('keydown', close);
    return () => {
      document.removeEventListener('pointerdown', close);
      document.removeEventListener('focusin', close);
      document.removeEventListener('keydown', close);
    };
  }, [open]);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={`Account: ${name}`}
        className={`flex h-9 w-9 items-center justify-center rounded-full bg-brand-deep text-sm font-bold text-white transition hover:bg-brand-deeper ${focusRing}`}
      >
        {name.charAt(0).toUpperCase()}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-60 rounded-2xl bg-white p-1.5 shadow-[0_20px_50px_-20px_rgba(8,54,64,0.35)] ring-1 ring-brand-line">
          <div className="px-3 py-2.5">
            <p className="truncate text-sm font-semibold text-brand-ink">{name}</p>
            <p className="truncate text-[13px] text-slate-500">{email}</p>
          </div>
          <div className="my-1 h-px bg-brand-line" />
          <button
            type="button"
            onClick={() => authService.logout()}
            className={`flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-brand-surface hover:text-brand-ink ${focusRing}`}
          >
            <LogOut className="hidden h-4 w-4 sm:block" aria-hidden />
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}
