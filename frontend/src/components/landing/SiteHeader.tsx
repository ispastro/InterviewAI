'use client';

import Link from 'next/link';
import { useEffect, useRef, useState, type MouseEvent } from 'react';
import { ArrowDownRight, Menu, X } from 'lucide-react';
import { motion } from 'framer-motion';
import { GITHUB_URL } from '@/lib/github';
import { GitHubStars } from './StarCount';
import { GetStarted } from './GetStarted';
import { Logo, focusRing } from './ui';

const links = [
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Feedback', href: '#feedback' },
  { label: 'FAQ', href: '#faq' },
];

/** stars: the star count rendered on the server; the header keeps it live from there. */
export function SiteHeader({ stars = null }: { stars?: number | null }) {
  const header = useRef<HTMLElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState<string | null>(null);

  // Highlight the section the reader is in.
  useEffect(() => {
    const sections = links
      .map((l) => document.querySelector<HTMLElement>(l.href))
      .filter((el): el is HTMLElement => el !== null);
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActive('#' + entry.target.id);
        }
      },
      { rootMargin: '-45% 0px -50% 0px' },
    );
    sections.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false);
    window.addEventListener('keydown', onKey);
    const dismiss = (event: Event) => {
      if (!header.current?.contains(event.target as Node)) setOpen(false);
    };
    const desktop = window.matchMedia('(min-width: 768px)');
    const close = () => setOpen(false);
    desktop.addEventListener('change', close);
    document.addEventListener('pointerdown', dismiss);
    document.addEventListener('focusin', dismiss);
    return () => {
      window.removeEventListener('keydown', onKey);
      desktop.removeEventListener('change', close);
      document.removeEventListener('pointerdown', dismiss);
      document.removeEventListener('focusin', dismiss);
    };
  }, [open]);

  // On the home page a link to "/" is a no-op, so scroll back to the top instead.
  const goHome = (e: MouseEvent<HTMLAnchorElement>) => {
    if (window.location.pathname !== '/') return;
    e.preventDefault();
    setOpen(false);
    window.history.replaceState(null, '', '/');
    window.scrollTo({ top: 0, behavior: 'smooth' });
    setActive(null);
  };

  return (
    <header ref={header} className="sticky top-0 z-50 mx-auto max-w-6xl px-3 pt-3 sm:px-6 sm:pt-4">
      <div className={`relative flex h-[60px] items-center justify-between rounded-[20px] border border-brand-ink/10 bg-white/95 pl-4 pr-2 backdrop-blur-xl transition-shadow duration-300 sm:h-16 sm:pl-5 sm:pr-2.5 lg:grid lg:grid-cols-[1fr_auto_1fr] ${
        scrolled || open
          ? 'shadow-[0_10px_32px_-10px_rgba(11,26,30,0.2)]'
          : 'shadow-[0_2px_4px_rgba(11,26,30,0.03),0_8px_28px_rgba(11,26,30,0.05)]'
      }`}>
        <Link href="/" onClick={goHome} aria-label="InterviewMe home" className={`justify-self-start rounded-lg ${focusRing}`}>
          <Logo />
        </Link>

        <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
          {links.map((link) => {
            const isActive = active === link.href;
            return (
              <a
                key={link.href}
                href={link.href}
                aria-current={isActive ? 'location' : undefined}
                className={`relative rounded-xl px-3 py-2.5 text-sm font-semibold hover:bg-brand-surface lg:px-4 transition-colors duration-200 hover:text-brand-deep ${
                  isActive ? 'text-brand-deep' : 'text-slate-600'
                } ${focusRing}`}
              >
                <span className="relative z-10">{link.label}</span>
                {isActive && (
                  <motion.span
                    layoutId="nav-active"
                    aria-hidden
                    className="absolute inset-0 rounded-xl bg-brand-mist"
                    transition={{ type: 'spring', stiffness: 500, damping: 40 }}
                  />
                )}
              </a>
            );
          })}
        </nav>

        <div className="flex items-center gap-1 justify-self-end sm:gap-3">
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className={`group flex h-11 min-w-11 items-center justify-center rounded-xl text-slate-600 transition-colors hover:bg-brand-surface hover:text-brand-deep sm:px-2 ${focusRing}`}
          >
            <span className="sr-only">Star InterviewMe on GitHub: </span>
            <GitHubStars initial={stars} />
          </a>
          <div className="hidden sm:block">
            <GetStarted size="sm" />
          </div>
          <button
            ref={toggle}
            type="button"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            aria-controls="mobile-menu"
            aria-label={open ? 'Close menu' : 'Open menu'}
            className={`flex h-11 w-11 items-center justify-center rounded-xl text-brand-ink transition hover:bg-brand-mist md:hidden ${focusRing}`}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {open && (
        <nav
          id="mobile-menu"
          aria-label="Mobile"
          className="absolute inset-x-3 top-full mt-2 max-h-[calc(100dvh-6rem)] overflow-y-auto rounded-[20px] border border-brand-line bg-white p-3 sm:inset-x-6 shadow-[0_24px_40px_-24px_rgba(11,26,30,0.3)] md:hidden"
        >
          <ul className="space-y-1">
            {links.map((link) => (
              <li key={link.href}>
                <a
                  href={link.href}
                  onClick={() => setOpen(false)}
                  aria-current={active === link.href ? 'location' : undefined}
                  className={`flex min-h-[48px] items-center justify-between rounded-xl px-3 text-sm font-semibold hover:bg-brand-mist ${
                    active === link.href ? 'bg-brand-mist text-brand-deep' : 'text-brand-ink'
                  } ${focusRing}`}
                >
                  {link.label}
                  <ArrowDownRight aria-hidden className="h-4 w-4 text-brand-text" />
                </a>
              </li>
            ))}
          </ul>
          <div className="mt-2 border-t border-brand-line pt-3 sm:hidden [&>a]:w-full [&>a]:justify-between">
            <GetStarted />
          </div>
        </nav>
      )}
    </header>
  );
}
