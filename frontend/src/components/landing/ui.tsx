import Link from 'next/link';
import { ArrowUpRight, Play } from 'lucide-react';
import type { ComponentType, ReactNode } from 'react';

/** Design tokens for the marketing pages. */
export const brand = {
  ink: '#0F1B1F',
  deep: '#0E4F5C',
  accent: '#1FB5AD',
  bright: '#3DD6D0',
  surface: '#F6F9F9',
};

export function GradientText({ children }: { children: ReactNode }) {
  return (
    <span className="bg-gradient-to-r from-[#0E8F8A] via-[#1FB5AD] to-[#3DD6D0] bg-clip-text text-transparent">
      {children}
    </span>
  );
}

export function Pill({
  icon: Icon,
  label,
  note,
}: {
  icon?: ComponentType<{ className?: string }>;
  label: string;
  note?: string;
}) {
  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-[#D7ECEA] bg-white p-1 pr-3 text-xs shadow-[0_1px_2px_rgba(15,27,31,0.04)]">
      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E3F6F4] px-2.5 py-1 font-semibold text-[#0E6F6B]">
        {Icon && <Icon className="h-3.5 w-3.5" />}
        {label}
      </span>
      {note && <span className="font-medium text-slate-600">{note}</span>}
    </div>
  );
}

export function PrimaryButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link
      href={href}
      className="group inline-flex items-center gap-3 rounded-xl bg-[#0E4F5C] py-1.5 pl-5 pr-1.5 text-sm font-semibold text-white shadow-[0_8px_20px_-8px_rgba(14,79,92,0.6)] transition hover:bg-[#0B4350]"
    >
      {children}
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#1FB5AD] transition group-hover:bg-[#3DD6D0]">
        <ArrowUpRight className="h-4 w-4 text-white" />
      </span>
    </Link>
  );
}

export function SecondaryButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-[#0F1B1F] transition hover:border-[#1FB5AD] hover:text-[#0E4F5C]"
    >
      {children}
      <Play className="h-3.5 w-3.5 fill-current" />
    </a>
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
}: {
  pill: string;
  note?: string;
  title?: string;
  highlight: string;
  rest?: string;
  description?: string;
  align?: 'left' | 'center';
}) {
  const centered = align === 'center';
  return (
    <div className={centered ? 'mx-auto max-w-2xl text-center' : 'max-w-xl'}>
      <Pill label={pill} note={note} />
      <h2 className="mt-5 text-3xl font-bold leading-[1.12] tracking-tight text-[#0F1B1F] sm:text-4xl">
        {title && <>{title} </>}
        <GradientText>{highlight}</GradientText>
        {rest && <> {rest}</>}
      </h2>
      {description && <p className="mt-4 text-[15px] leading-relaxed text-slate-600">{description}</p>}
    </div>
  );
}

export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className="flex items-center gap-2">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-[#1FB5AD] to-[#0E4F5C] shadow-sm">
        <span className="h-3.5 w-3.5 rounded-full border-[3px] border-white" />
      </span>
      <span className={`text-lg font-bold tracking-tight ${light ? 'text-white' : 'text-[#0F1B1F]'}`}>
        Interview<span className="text-[#1FB5AD]">Me</span>
      </span>
    </span>
  );
}
