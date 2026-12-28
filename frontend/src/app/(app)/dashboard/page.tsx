'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Check, ChevronRight, Clock, KeyRound, Plus } from 'lucide-react';
import { useProfile } from '@/components/app/AppShell';
import { Button, ButtonLink, Card, Spinner, focusRing } from '@/components/app/ui';
import { Waveform } from '@/components/landing/Waveform';
import {
  hasActiveDefault, interviewsApi, keysApi, plansApi, planTitle, relativeDate,
  type Credential, type InterviewSummary, type PlanSummary,
} from '@/lib/practice-api';

export default function DashboardPage() {
  const profile = useProfile();
  const keys = useQuery({ queryKey: ['keys'], queryFn: keysApi.list });
  const plans = useQuery({ queryKey: ['plans'], queryFn: plansApi.list });
  const recent = useQuery({ queryKey: ['interviews', 'recent'], queryFn: interviewsApi.recent, staleTime: 0 });
  const name = profile.data?.display_name.trim().split(/\s+/)[0];
  const ready = keys.data && hasActiveDefault(keys.data);
  const active = recent.data?.find(item => item.status === 'in_progress');

  return (
    <div className="space-y-9">
      <section className="relative isolate overflow-hidden rounded-3xl bg-gradient-to-br from-brand-deep to-[#06222d] px-6 py-9 text-white sm:px-10 sm:py-12">
        <div className="absolute inset-y-0 right-0 -z-10 w-full opacity-60 [mask-image:linear-gradient(to_right,transparent_25%,black)]">
          <Waveform />
        </div>
        <p className="mb-3 text-xs font-semibold uppercase tracking-[0.16em] text-teal-200">Practice dashboard</p>
        <h1 className="break-words text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
          {name ? `Hi, ${name}` : 'Your workspace'}
        </h1>
        {keys.data ? (
          <NextStep keys={keys.data} active={active} />
        ) : keys.isError ? (
          <Retry subject="your AI keys" retry={keys.refetch} />
        ) : <p role="status" className="mt-3">Checking your AI key…</p>}
      </section>

      {plans.data?.length === 0 && recent.data?.length === 0 && ready !== undefined && (
        <Onboarding ready={ready} />
      )}

      {recent.isPending ? <Spinner label="Loading recent interviews" /> : recent.isError ? (
        <Retry subject="recent interviews" retry={recent.refetch} />
      ) : recent.data.length > 0 && <RecentInterviews interviews={recent.data} />}

      {plans.isPending ? <Spinner label="Loading plans" /> : plans.isError ? (
        <Retry subject="practice plans" retry={plans.refetch} />
      ) : plans.data.length > 0 && <PlanList plans={plans.data} showCreate={Boolean(active && ready)} />}
    </div>
  );
}

function NextStep({ keys, active }: { keys: Credential[]; active?: InterviewSummary }) {
  const ready = hasActiveDefault(keys);
  const action = !ready
    ? keys.length
      ? { title: 'Manage keys', href: '/keys', text: 'Check your default AI key or choose another to continue practising.' }
      : { title: 'Connect AI key', href: '/keys', text: 'Connect your AI provider to practise for a job you want.' }
    : active
      ? { title: 'Resume interview', href: `/interviews/${active.id}`, text: `Pick up where you left off with ${planTitle(active)}.` }
      : { title: 'New practice plan', href: '/plans/new', text: 'Turn a job post into questions tailored to the role.' };

  return (
    <>
      <p className="mt-2 max-w-lg break-words text-[15px] leading-relaxed text-teal-50">{action.text}</p>
      <ButtonLink href={action.href} variant="secondary" className="mt-6" icon={!ready ? KeyRound : active ? ArrowRight : Plus}>
        {action.title}
      </ButtonLink>
    </>
  );
}

function Retry({ subject, retry }: { subject: string; retry: () => void }) {
  return (
    <div role="alert" className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white p-4 text-sm text-brand-ink">
      Couldn’t load {subject}.
      <Button size="sm" onClick={() => retry()}>Try again</Button>
    </div>
  );
}

function Onboarding({ ready }: { ready: boolean }) {
  const steps = [
    ['Connect your AI key', 'We encrypt your key before saving it. Your provider may charge for usage.'],
    ['Paste a job post', 'Add your CV if you want questions about your own experience.'],
    ['Practise and review', 'Answer follow-ups and get a skill report with examples from your answers.'],
  ];
  return (
    <section aria-labelledby="setup">
      <h2 id="setup" className="text-xl font-bold tracking-tight">Your first interview</h2>
      <ol className="mt-4 grid gap-6 rounded-2xl border border-brand-line bg-white p-6 md:grid-cols-3">
        {steps.map(([heading, copy], index) => (
          <li key={heading}>
            <span className="mb-3 grid size-8 place-items-center rounded-full bg-brand-mist text-sm font-semibold text-brand-deep">
              {ready && index === 0 ? <Check size={16} aria-label="Completed" /> : index + 1}
            </span>
            <h3 className="font-bold">{heading}</h3>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">{copy}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

function RecentInterviews({ interviews }: { interviews: InterviewSummary[] }) {
  return (
    <section aria-labelledby="recent">
      <h2 id="recent" className="mb-4 text-xl font-bold tracking-tight">Recent interviews</h2>
      <Card className="divide-y divide-brand-line">
        {interviews.map(item => (
          <Link key={item.id} href={`/interviews/${item.id}`}
            className={`flex items-center gap-3 rounded-xl p-4 text-sm hover:bg-brand-mist/50 sm:px-6 ${focusRing}`}>
            <div className="min-w-0 flex-1">
              <p className="truncate font-bold">{planTitle(item)}</p>
              <p className="mt-1 text-xs text-slate-500">{relativeDate(item.created_at)} · {item.duration_minutes} min</p>
            </div>
            <span className="text-right text-sm font-semibold text-brand-text">
              {item.status === 'in_progress' ? 'Resume' : item.status === 'finished' ? 'Get feedback' :
                item.overall_score === null ? 'View report' : `${item.overall_score.toFixed(1)} / 4`}
            </span>
            <ChevronRight aria-hidden size={16} className="text-slate-400" />
          </Link>
        ))}
      </Card>
    </section>
  );
}

function PlanList({ plans, showCreate }: { plans: PlanSummary[]; showCreate: boolean }) {
  const [visible, setVisible] = useState(6);
  return (
    <section aria-labelledby="plans">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 id="plans" className="text-xl font-bold tracking-tight">Practice plans</h2>
        {showCreate && <ButtonLink href="/plans/new" size="sm" icon={Plus}>New plan</ButtonLink>}
      </div>
      <ul className="grid gap-4 sm:grid-cols-2">
        {plans.slice(0, visible).map(plan => (
          <li key={plan.id} className="min-w-0">
            <Link href={`/plans/${plan.id}`} className={`block rounded-2xl border border-brand-line bg-white p-5 transition-colors hover:border-brand sm:p-6 ${focusRing}`}>
              <div className="flex items-center justify-between gap-3">
                <h3 className="truncate font-bold">{planTitle(plan)}</h3>
                <ArrowRight aria-hidden size={17} className="shrink-0 text-brand-text" />
              </div>
              <p className="mt-3 flex items-center gap-2 text-xs text-slate-600">
                <Clock size={14} aria-hidden /> {plan.duration_minutes} min · Updated {relativeDate(plan.updated_at).toLowerCase()}
              </p>
            </Link>
          </li>
        ))}
      </ul>
      {visible < plans.length && <Button className="mt-4" variant="secondary" onClick={() => setVisible(n => n + 6)}>Show more plans</Button>}
    </section>
  );
}
