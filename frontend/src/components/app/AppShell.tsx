'use client';

import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { KeyRound, LogOut, ScrollText } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { authService } from '@/services/auth.service';
import { config } from '@/lib/config';
import { BrandMark } from '@/components/landing/icons';
import { Spinner, focusRing } from './ui';

const NAV = [
  { href: '/dashboard', label: 'Plans', icon: ScrollText, match: (p: string) => p === '/dashboard' || p.startsWith('/plans') },
  { href: '/keys', label: 'AI key', icon: KeyRound, match: (p: string) => p.startsWith('/keys') },
];

// The session token lives in localStorage, which only exists in the browser.
const subscribe = (onChange: () => void) => {
  window.addEventListener('storage', onChange);
  return () => window.removeEventListener('storage', onChange);
};
const readToken = () => localStorage.getItem(config.JWT_STORAGE_KEY);

export function AppShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const token = useSyncExternalStore(subscribe, readToken, () => undefined);

  // undefined = still on the server render; null = signed out.
  useEffect(() => {
    if (token === null) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [token, pathname, router]);

  const me = useQuery({
    queryKey: ['me', token],
    queryFn: () => authService.getCurrentUser(),
    enabled: Boolean(token),
    staleTime: 5 * 60_000,
  });

  if (!token || !me.data) return <Spinner label="Opening your workspace" />;

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-brand-line bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-5xl items-center gap-6 px-5 sm:px-6">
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
                  className={`inline-flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-semibold transition ${
                    active ? 'bg-brand-mist text-brand-deep' : 'text-slate-500 hover:text-brand-ink'
                  } ${focusRing}`}
                >
                  <Icon className="h-4 w-4" aria-hidden />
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
  const { logout } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === 'Escape' : !ref.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', close);
    return () => {
      document.removeEventListener('mousedown', close);
      document.removeEventListener('keydown', close);
    };
  }, [open]);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label={`Account: ${name}`}
        className={`flex h-9 w-9 items-center justify-center rounded-full bg-brand-deep text-sm font-bold text-white transition hover:bg-brand-deeper ${focusRing}`}
      >
        {name.charAt(0).toUpperCase()}
      </button>
      {open && (
        <div role="menu" className="absolute right-0 mt-2 w-60 rounded-2xl bg-white p-1.5 shadow-[0_20px_50px_-20px_rgba(8,54,64,0.35)] ring-1 ring-brand-line">
          <div className="px-3 py-2.5">
            <p className="truncate text-sm font-semibold text-brand-ink">{name}</p>
            <p className="truncate text-[13px] text-slate-500">{email}</p>
          </div>
          <div className="my-1 h-px bg-brand-line" />
          <button
            type="button"
            role="menuitem"
            onClick={logout}
            className={`flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-brand-surface hover:text-brand-ink ${focusRing}`}
          >
            <LogOut className="h-4 w-4" aria-hidden />
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}
