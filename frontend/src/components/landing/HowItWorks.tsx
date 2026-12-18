import { Check, Copy, Link2 } from 'lucide-react';
import type { ReactNode } from 'react';

/**
 * How it works, shown as the product at each step rather than icons:
 * the job form, the generated plan, the invite link and the shortlist.
 */
const steps: { title: string; text: string; artifact: ReactNode }[] = [
  {
    title: 'Describe the role',
    text: 'Paste the job description and list what matters: skills to assess and the values your team lives by.',
    artifact: <RoleForm />,
  },
  {
    title: 'Approve the plan',
    text: 'Competencies, questions and rubrics are drafted for the role. Edit anything, then approve.',
    artifact: <PlanReview />,
  },
  {
    title: 'Share one link',
    text: 'Candidates interview when it suits them, on any device. No scheduling, no time zones.',
    artifact: <InviteLink />,
  },
  {
    title: 'Decide on evidence',
    text: 'A ranked shortlist with quotes behind every score, and a queue for anything that needs a human eye.',
    artifact: <Shortlist />,
  },
];

export function HowItWorks() {
  return (
    <ol className="relative grid gap-x-6 gap-y-14 md:grid-cols-2 lg:grid-cols-4">
      {/* The flow line connecting the steps */}
      <span aria-hidden className="absolute left-0 right-0 top-[7px] hidden h-px bg-brand-line lg:block" />
      <span
        aria-hidden
        className="absolute left-0 top-[7px] hidden h-px w-3/4 bg-gradient-to-r from-brand via-brand to-transparent lg:block"
      />
      {steps.map((step, i) => (
        <li key={step.title} className="relative">
          <div className="flex items-center gap-1">
            <span
              aria-hidden
              className={`relative z-10 h-[15px] w-[15px] rounded-full border-[3px] ${
                i < 3 ? 'border-brand bg-white' : 'border-brand-line bg-white'
              }`}
            />
            <span className="relative z-10 bg-[#F9FBFB] px-2 font-mono text-[11px] font-medium tracking-[0.2em] text-slate-400">
              {String(i + 1).padStart(2, '0')}
            </span>
          </div>

          <div aria-hidden className="mt-6 h-[188px] overflow-hidden rounded-xl bg-white p-4 ring-1 ring-brand-ink/[0.08]">
            {step.artifact}
          </div>

          <h3 className="mt-6 text-lg font-semibold tracking-tight text-brand-ink">{step.title}</h3>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-500">{step.text}</p>
        </li>
      ))}
    </ol>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <p className="text-[10px] font-medium text-slate-400">{label}</p>
      <div className="mt-1">{children}</div>
    </div>
  );
}

function RoleForm() {
  return (
    <div className="space-y-3">
      <Field label="Job title">
        <div className="rounded-md px-2.5 py-1.5 text-[12px] font-medium text-brand-ink ring-1 ring-slate-200">
          Senior Backend Engineer
          <span className="ml-0.5 inline-block h-3 w-px translate-y-0.5 animate-pulse bg-brand-ink motion-reduce:animate-none" />
        </div>
      </Field>
      <Field label="Must-have skills">
        <div className="flex flex-wrap gap-1">
          {['Python', 'PostgreSQL', 'Event queues'].map((t) => (
            <span key={t} className="rounded px-1.5 py-0.5 text-[10.5px] text-slate-600 ring-1 ring-slate-200">
              {t}
            </span>
          ))}
        </div>
      </Field>
      <Field label="Culture values">
        <div className="flex flex-wrap gap-1">
          {['Ownership', 'Candour'].map((t) => (
            <span key={t} className="rounded bg-brand-mist px-1.5 py-0.5 text-[10.5px] font-medium text-brand-text">
              {t}
            </span>
          ))}
        </div>
      </Field>
    </div>
  );
}

function PlanReview() {
  const items = [
    ['Distributed systems', 3],
    ['Data modelling', 2],
    ['Incident ownership', 2],
    ['Candour in feedback', 2],
  ] as const;
  return (
    <div className="flex h-full flex-col">
      <p className="text-[11px] font-semibold text-brand-ink">Interview plan · 9 questions</p>
      <ul className="mt-2 flex-1 divide-y divide-slate-100">
        {items.map(([name, count]) => (
          <li key={name} className="flex items-center justify-between py-1.5 text-[11px]">
            <span className="flex items-center gap-1.5 text-slate-600">
              <Check className="h-3 w-3 text-brand" /> {name}
            </span>
            <span className="tabular-nums text-slate-400">{count}q</span>
          </li>
        ))}
      </ul>
      <div className="flex justify-end">
        <span className="rounded-md bg-brand-ink px-2.5 py-1 text-[10.5px] font-semibold text-white">Approve plan</span>
      </div>
    </div>
  );
}

function InviteLink() {
  return (
    <div className="flex h-full flex-col">
      <p className="text-[11px] font-semibold text-brand-ink">Candidate link</p>
      <div className="mt-2 flex items-center gap-2 rounded-md bg-slate-50 px-2.5 py-2 ring-1 ring-slate-200">
        <Link2 className="h-3.5 w-3.5 text-slate-400" />
        <span className="flex-1 truncate font-mono text-[10.5px] text-slate-600">interviewme.ai/i/acme-sbe</span>
        <Copy className="h-3.5 w-3.5 text-slate-400" />
      </div>
      <div className="mt-auto space-y-1.5">
        <div className="flex justify-between text-[10.5px]">
          <span className="text-slate-500">14 invited</span>
          <span className="font-semibold tabular-nums text-brand-ink">9 completed</span>
        </div>
        <div className="h-1.5 rounded-full bg-slate-100">
          <div className="h-1.5 w-[64%] rounded-full bg-brand" />
        </div>
        <p className="text-[10px] text-slate-400">Last interview finished 12 min ago</p>
      </div>
    </div>
  );
}

function Shortlist() {
  const rows = [
    ['Amara O.', '4.4', 'Advance'],
    ['Priya N.', '4.1', 'Advance'],
    ['Daniel M.', '3.1', 'Review'],
    ['Sofia R.', '2.6', 'Decline'],
  ] as const;
  const tone: Record<string, string> = {
    Advance: 'text-emerald-700',
    Review: 'text-amber-700',
    Decline: 'text-slate-400',
  };
  return (
    <div>
      <p className="text-[11px] font-semibold text-brand-ink">Shortlist · ranked by rubric</p>
      <ul className="mt-2 divide-y divide-slate-100">
        {rows.map(([name, score, status], i) => (
          <li key={name} className="flex items-center gap-2 py-1.5 text-[11px]">
            <span className="w-3 tabular-nums text-slate-400">{i + 1}</span>
            <span className="flex-1 font-medium text-slate-700">{name}</span>
            <span className="w-7 text-right font-semibold tabular-nums text-brand-ink">{score}</span>
            <span className={`w-14 text-right text-[10.5px] font-semibold ${tone[status]}`}>{status}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
