'use client';

import Link from 'next/link';
import { useEffect, useState, type MouseEvent } from 'react';
import { Menu, X } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { GITHUB_URL } from '@/lib/github';
import { GitHubMark } from './icons';
import { GitHubStars } from './StarCount';
import { Logo, PrimaryButton, focusRing } from './ui';

const links = [
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Feedback', href: '#feedback' },
  { label: 'FAQ', href: '#faq' },
];

/** stars: the star count rendered on the server; the header keeps it live from there. */
export function SiteHeader({ stars = null }: { stars?: number | null }) {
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
    return () => window.removeEventListener('keydown', onKey);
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
    <header
      className={`sticky top-0 z-50 transition-[background-color,box-shadow,border-color] duration-300 ${
        scrolled || open
          ? 'border-b border-brand-line/80 bg-white/80 shadow-[0_8px_30px_-20px_rgba(11,26,30,0.25)] backdrop-blur-xl'
          : 'border-b border-transparent bg-transparent'
      }`}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5 sm:px-6">
        <Link href="/" onClick={goHome} aria-label="InterviewMe home" className={`rounded-lg ${focusRing}`}>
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
                className={`relative rounded-lg px-3.5 py-2 text-sm font-medium transition-colors duration-200 hover:text-brand-deep ${
                  isActive ? 'text-brand-deep' : 'text-slate-600'
                } ${focusRing}`}
              >
                {link.label}
                {/* One underline that slides to whichever section is in view. */}
                {isActive && (
                  <motion.span
                    layoutId="nav-active"
                    aria-hidden
                    className="absolute inset-x-3.5 -bottom-0.5 h-[2px] rounded-full bg-brand"
                    transition={{ type: 'spring', stiffness: 500, damping: 40 }}
                  />
                )}
              </a>
            );
          })}
        </nav>

        <div className="flex items-center gap-2 sm:gap-4">
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className={`group mr-1 hidden h-10 w-10 items-center justify-center rounded-lg text-slate-600 transition-colors duration-200 hover:text-brand-deep sm:flex ${focusRing}`}
          >
            <span className="sr-only">Star InterviewMe on GitHub: </span>
            <GitHubStars initial={stars} />
          </a>
          <div className="hidden sm:block">
            <PrimaryButton href="/register" size="sm">
              Get started
            </PrimaryButton>
          </div>
          <button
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

      <AnimatePresence>
        {open && (
          <motion.nav
            id="mobile-menu"
            aria-label="Mobile"
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8, transition: { duration: 0.15 } }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="absolute inset-x-0 top-full border-t border-brand-line bg-white px-5 pb-6 pt-3 shadow-[0_24px_40px_-24px_rgba(11,26,30,0.3)] md:hidden"
          >
            <ul className="space-y-1">
              {links.map((link) => (
                <li key={link.href}>
                  <a
                    href={link.href}
                    onClick={() => setOpen(false)}
                    aria-current={active === link.href ? 'location' : undefined}
                    className={`flex min-h-[48px] items-center rounded-xl px-3 text-base font-medium hover:bg-brand-mist ${
                      active === link.href ? 'text-brand-deep' : 'text-brand-ink'
                    } ${focusRing}`}
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex items-center gap-3 border-t border-brand-line pt-4">
              <a
                href={GITHUB_URL}
                target="_blank"
                rel="noopener noreferrer"
                className={`flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-xl border border-slate-200 text-sm font-semibold ${focusRing}`}
              >
                <GitHubMark className="h-4 w-4" />
                GitHub
              </a>
              <PrimaryButton href="/register" size="sm">
                Get started
              </PrimaryButton>
            </div>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
