'use client';

import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Check, Clock, KeyRound, Plus } from 'lucide-react';
import { authService } from '@/services/auth.service';
import { keysApi, plansApi, relativeDate, type PlanSummary } from '@/lib/practice-api';
import { Badge, ButtonLink, Card, ErrorNote, PageHeader, Spinner, errorMessage, focusRing } from '@/components/app/ui';

export default function DashboardPage() {
  const me = useQuery({ queryKey: ['me'], queryFn: () => authService.getCurrentUser() });
  const keys = useQuery({ queryKey: ['keys'], queryFn: keysApi.list });
  const plans = useQuery({ queryKey: ['plans'], queryFn: plansApi.list });

  if (keys.isPending || plans.isPending) return <Spinner />;
  if (keys.isError || plans.isError) return <ErrorNote>{errorMessage(keys.error ?? plans.error)}</ErrorNote>;

  const hasKey = keys.data.some((k) => k.status === 'active');
  const firstName = me.data?.display_name.split(' ')[0];

  return (
    <>
      <PageHeader
        title={firstName ? `Hi, ${firstName}` : 'Your plans'}
        subtitle="Paste a job post and practise for exactly that role."
        action={hasKey && plans.data.length > 0 ? <ButtonLink href="/plans/new" icon={Plus}>New plan</ButtonLink> : undefined}
      />

      {!hasKey ? (
        <GetStarted hasAnyKey={keys.data.length > 0} />
      ) : plans.data.length === 0 ? (
        <FirstPlan />
      ) : (
        <PlanList plans={plans.data} />
      )}
    </>
  );
}

function GetStarted({ hasAnyKey }: { hasAnyKey: boolean }) {
  const steps = [
    { title: 'Add your AI key', text: 'OpenAI, Claude, Groq, Gemini or OpenRouter. Groq and Gemini are free.' },
    { title: 'Paste a job post', text: 'Any role, any company. We pull out what it really asks for.' },
    { title: 'Practise', text: 'Answer the questions that job would ask, and see where you’re weak.' },
  ];
  return (
    <Card className="overflow-hidden">
      <div className="border-b border-brand-line bg-[radial-gradient(120%_120%_at_0%_0%,#EAF7F5,transparent_60%)] p-6 sm:p-8">
        <p className="text-lg font-bold tracking-tight">Three steps to your first mock interview</p>
        <p className="mt-1 text-[15px] text-slate-500">
          {hasAnyKey ? 'Your saved key isn’t working right now. Check it or add another.' : 'Start by connecting the AI you want to use. It runs on your own key.'}
        </p>
      </div>
      <ol className="divide-y divide-brand-line">
        {steps.map((step, i) => (
          <li key={step.title} className="flex items-start gap-4 p-6 sm:px-8">
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                i === 0 ? 'bg-brand-deep text-white' : 'bg-slate-100 text-slate-400'
              }`}
            >
              {i + 1}
            </span>
            <div className="min-w-0 flex-1">
              <p className={`font-semibold ${i === 0 ? 'text-brand-ink' : 'text-slate-400'}`}>{step.title}</p>
              <p className={`mt-0.5 text-sm ${i === 0 ? 'text-slate-500' : 'text-slate-400'}`}>{step.text}</p>
            </div>
            {i === 0 && (
              <ButtonLink href="/keys" icon={KeyRound} size="sm">
                {hasAnyKey ? 'Fix key' : 'Add key'}
              </ButtonLink>
            )}
          </li>
        ))}
      </ol>
    </Card>
  );
}

function FirstPlan() {
  return (
    <Card className="flex flex-col items-center px-6 py-16 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
        <Check className="h-6 w-6" aria-hidden />
      </span>
      <p className="mt-5 text-lg font-bold tracking-tight">Your key is ready</p>
      <p className="mt-1.5 max-w-sm text-[15px] text-slate-500">
        Paste the job post you’re applying for. You’ll get the skills it tests and the questions to expect.
      </p>
      <ButtonLink href="/plans/new" icon={Plus} className="mt-7">
        Paste your first job post
      </ButtonLink>
    </Card>
  );
}

function PlanList({ plans }: { plans: PlanSummary[] }) {
  return (
    <ul className="grid gap-3 sm:grid-cols-2">
      {plans.map((plan) => (
        <li key={plan.id}>
          <Link
            href={`/plans/${plan.id}`}
            className={`group flex h-full flex-col rounded-2xl bg-white p-5 ring-1 ring-brand-line transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_18px_40px_-24px_rgba(8,54,64,0.45)] hover:ring-brand/40 ${focusRing}`}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="truncate text-[17px] font-bold tracking-tight text-brand-ink">{plan.role_title}</p>
                <p className="mt-0.5 truncate text-sm text-slate-500">
                  {[plan.company, plan.seniority].filter(Boolean).join(' · ') || 'Company not named'}
                </p>
              </div>
              <ArrowRight
                className="mt-1 h-4 w-4 shrink-0 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-brand-text"
                aria-hidden
              />
            </div>
            <div className="mt-5 flex items-center gap-2">
              <Badge tone="brand">
                <Clock className="h-3 w-3" aria-hidden />
                {plan.duration_minutes} min
              </Badge>
              <span className="text-[12.5px] text-slate-400">{relativeDate(plan.updated_at)}</span>
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}
