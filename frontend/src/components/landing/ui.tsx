import Link from 'next/link';
import { ArrowUpRight, Play } from 'lucide-react';
import type { ComponentType, ReactNode } from 'react';
import { BrandMark } from './icons';

const focusRing =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2';

export function Container({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-6xl px-5 sm:px-6 ${className}`}>{children}</div>;
}

/** Accent text. The gradient stays at 3:1 or better on white, the minimum for large text. */
export function GradientText({ children }: { children: ReactNode }) {
  return (
    <span className="bg-gradient-to-r from-[#0A6F6B] via-[#0B8781] to-[#13A39B] bg-clip-text text-transparent">
      {children}
    </span>
  );
}

export function Pill({
  icon: Icon,
  label,
  note,
  tone = 'light',
}: {
  icon?: ComponentType<{ className?: string }>;
  label: string;
  note?: string;
  tone?: 'light' | 'dark';
}) {
  const dark = tone === 'dark';
  return (
    <div
      className={`inline-flex items-center gap-2 rounded-full border p-1 pr-3.5 text-xs ${
        dark ? 'border-white/15 bg-white/5' : 'border-brand-line bg-white shadow-[0_1px_2px_rgba(11,26,30,0.04)]'
      }`}
    >
      <span
        className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-semibold ${
          dark ? 'bg-brand/20 text-brand-bright' : 'bg-brand-mist text-brand-text'
        }`}
      >
        {Icon && <Icon className="h-3.5 w-3.5" aria-hidden />}
        {label}
      </span>
      {note && <span className={`font-medium ${dark ? 'text-white/70' : 'text-slate-600'}`}>{note}</span>}
    </div>
  );
}

export function PrimaryButton({
  href,
  children,
  size = 'md',
  light = false,
}: {
  href: string;
  children: ReactNode;
  size?: 'sm' | 'md';
  light?: boolean;
}) {
  const small = size === 'sm';
  return (
    <Link
      href={href}
      className={`group inline-flex min-h-[44px] items-center gap-3 rounded-xl font-semibold transition duration-200 active:scale-[0.98] ${light ? 'bg-white text-brand-deeper hover:bg-teal-50' : 'bg-brand-deep text-white hover:bg-brand-deeper'} ${focusRing} ${
        small ? 'py-1.5 pl-4 pr-1.5 text-[13px]' : 'py-1.5 pl-5 pr-1.5 text-sm'
      }`}
    >
      {children}
      <span
        aria-hidden
        className={`flex items-center justify-center rounded-lg transition duration-200 ${light ? 'bg-brand-deep group-hover:bg-brand-deeper' : 'bg-brand group-hover:bg-brand-bright'} ${
          small ? 'h-7 w-7' : 'h-8 w-8'
        }`}
      >
        <ArrowUpRight className="h-4 w-4 text-white transition duration-200 group-hover:rotate-45" />
      </span>
    </Link>
  );
}

export function SecondaryButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      className={`inline-flex min-h-[44px] items-center gap-2.5 rounded-xl px-4 text-sm font-semibold text-white transition duration-200 hover:bg-white/10 active:scale-[0.98] ${focusRing}`}
    >
      <span aria-hidden className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-mist">
        <Play className="ml-0.5 h-3 w-3 fill-brand-text text-brand-text" />
      </span>
      {children}
    </a>
  );
}

/** Small monospace section label, e.g. "02 / Platform". */
export function Eyebrow({ index, children, light = false }: { index?: string; children: ReactNode; light?: boolean }) {
  return (
    <p
      className={`flex items-center gap-2 font-mono text-[11px] font-medium uppercase tracking-[0.2em] ${
        light ? 'text-brand-bright' : 'text-brand-text'
      }`}
    >
      <span aria-hidden className={`h-1.5 w-1.5 rounded-[2px] ${light ? 'bg-brand-bright' : 'bg-brand'}`} />
      {index && <span className={light ? 'text-white/50' : 'text-slate-400'}>{index} /</span>}
      {children}
    </p>
  );
}

export function SectionHeading({
  pill,
  note,
  title,
  highlight,
  rest,
  description,
  align = 'left',
  id,
}: {
  pill: string;
  note?: string;
  title?: string;
  highlight: string;
  rest?: string;
  description?: string;
  align?: 'left' | 'center';
  id?: string;
}) {
  const centered = align === 'center';
  return (
    <div className={centered ? 'mx-auto max-w-2xl text-center [&>p:first-child]:justify-center' : 'max-w-xl'}>
      <Eyebrow index={note}>{pill}</Eyebrow>
      <h2
        id={id}
        className="mt-5 text-[2.1rem] font-bold leading-[1.05] tracking-[-0.035em] text-brand-ink [text-wrap:balance] sm:text-5xl"
      >
        {title && <>{title} </>}
        <GradientText>{highlight}</GradientText>
        {rest && <> {rest}</>}
      </h2>
      {description && <p className="mt-5 text-[17px] leading-relaxed text-slate-500 [text-wrap:pretty]">{description}</p>}
    </div>
  );
}

/** The mark, with the "InterviewMe" name beside it unless markOnly is set. */
export function Logo({ markOnly = false, light = false }: { markOnly?: boolean; light?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <BrandMark className={`${markOnly ? 'h-9 w-9' : 'h-8 w-8'} drop-shadow-[0_2px_6px_rgba(14,79,92,0.25)]`} />
      {!markOnly && (
        <span className={`text-[17px] font-bold tracking-tight ${light ? 'text-white' : 'text-brand-ink'}`}>
          Interview<span className={light ? 'text-teal-200' : 'text-brand-text'}>Me</span>
        </span>
      )}
    </span>
  );
}

export { focusRing };
