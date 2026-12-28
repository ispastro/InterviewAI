'use client';

import { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { ChevronDown, ChevronRight, Clock, Mic, RefreshCw, Trash2 } from 'lucide-react';
import {
  interviewsApi,
  plansApi,
  relativeDate,
  scoreLabel,
  type Competency,
  type InterviewSummary,
  type Plan,
  type PlanQuestion,
} from '@/lib/practice-api';
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner, errorMessage, focusRing } from '@/components/app/ui';

const KIND_LABEL: Record<PlanQuestion['kind'], string> = {
  behavioral: 'Behavioural',
  technical: 'Technical',
  situational: 'Situational',
  motivation: 'Motivation',
};

export default function PlanPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const plan = useQuery({ queryKey: ['plan', id], queryFn: () => plansApi.get(id) });

  const regenerate = useMutation({
    mutationFn: () => plansApi.regenerate(id),
    onSuccess: (fresh) => {
      queryClient.setQueryData(['plan', id], fresh);
      queryClient.invalidateQueries({ queryKey: ['plans'] });
    },
  });
  const start = useMutation({
    mutationFn: () => interviewsApi.start(id),
    onSuccess: (interview) => {
      queryClient.setQueryData(['interview', interview.id], interview);
      queryClient.invalidateQueries({ queryKey: ['interviews'] });
      router.push(`/interviews/${interview.id}`);
    },
  });
  const remove = useMutation({
    mutationFn: () => plansApi.remove(id),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ['plan', id] });
      queryClient.invalidateQueries({ queryKey: ['plans'] });
      queryClient.invalidateQueries({ queryKey: ['interviews'] });
      router.replace('/dashboard');
    },
  });

  if (plan.isPending) return <Spinner />;
  if (plan.isError) {
    return (
      <>
        <PageHeader title="Plan not found" back={{ href: '/dashboard', label: 'Plans' }} />
        <ErrorNote>{errorMessage(plan.error, 'This plan doesn’t exist or was deleted.')}</ErrorNote>
      </>
    );
  }

  const p = plan.data;
  const busy = regenerate.isPending || remove.isPending || start.isPending;

  return (
    <>
      <PageHeader
        back={{ href: '/dashboard', label: 'Plans' }}
        title={p.role_title}
        subtitle={
          <span className="inline-flex flex-wrap items-center gap-x-2 gap-y-1">
            {[p.company, p.seniority].filter(Boolean).join(' · ')}
            <Badge tone="brand">
              <Clock className="h-3 w-3" aria-hidden />
              {p.duration_minutes} min
            </Badge>
          </span>
        }
      />

      <div className="mb-8 flex flex-col gap-4 rounded-2xl bg-gradient-to-br from-brand-deeper to-brand-deep p-6 text-white sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-lg font-bold tracking-tight">Ready when you are</p>
          <p className="mt-0.5 text-[14.5px] text-white/70">
            {p.questions.length} questions across {p.competencies.length} skills, run on your own AI key.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => start.mutate()}
            className={`inline-flex h-11 items-center gap-2 rounded-xl bg-white px-5 text-sm font-semibold text-brand-deeper transition hover:bg-brand-mist active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60 ${focusRing}`}
          >
            <Mic className="h-4 w-4" aria-hidden />
            {start.isPending ? 'Starting…' : 'Start interview'}
          </button>
        </div>
      </div>

      {(regenerate.isError || remove.isError || start.isError) && (
        <div className="mb-6">
          <ErrorNote>{errorMessage(regenerate.error ?? remove.error ?? start.error)}</ErrorNote>
        </div>
      )}

      <div className={`space-y-10 transition-opacity ${regenerate.isPending ? 'pointer-events-none opacity-50' : ''}`}>
        <PastInterviews planId={p.id} />
        <Skills competencies={p.competencies} />
        <Questions plan={p} />
      </div>

      <footer className="mt-12 flex flex-col gap-4 border-t border-brand-line pt-6 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-[12.5px] text-slate-400">
          Written by {p.model} · {(p.input_tokens + p.output_tokens).toLocaleString()} tokens on your key
        </p>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            icon={RefreshCw}
            loading={regenerate.isPending}
            disabled={busy}
            onClick={() => regenerate.mutate()}
          >
            {regenerate.isPending ? 'Rewriting…' : 'Rewrite plan'}
          </Button>
          <DeleteButton disabled={busy} loading={remove.isPending} onConfirm={() => remove.mutate()} />
        </div>
      </footer>
    </>
  );
}

const STATUS_TEXT: Record<InterviewSummary['status'], string> = {
  in_progress: 'In progress',
  finished: 'Awaiting feedback',
  scored: 'Feedback ready',
};

function PastInterviews({ planId }: { planId: string }) {
  const interviews = useQuery({ queryKey: ['interviews', planId], queryFn: () => interviewsApi.list(planId) });
  if (!interviews.data?.length) return null;
  return (
    <section>
      <h2 className="mb-3 text-[13px] font-semibold uppercase tracking-wider text-slate-500">Your interviews</h2>
      <Card className="divide-y divide-brand-line">
        {interviews.data.map((interview) => (
          <Link
            key={interview.id}
            href={`/interviews/${interview.id}`}
            className={`flex items-center justify-between gap-4 px-5 py-3.5 transition hover:bg-brand-surface ${focusRing}`}
          >
            <span className="text-[14.5px] font-medium">{relativeDate(interview.created_at)}</span>
            <span className="flex items-center gap-3 text-[13px] text-slate-500">
              {interview.status === 'scored' ? (
                <Badge tone="brand">{scoreLabel(interview.overall_score)}</Badge>
              ) : (
                STATUS_TEXT[interview.status]
              )}
              <ChevronRight className="h-4 w-4" aria-hidden />
            </span>
          </Link>
        ))}
      </Card>
    </section>
  );
}

function DeleteButton({ disabled, loading, onConfirm }: { disabled: boolean; loading: boolean; onConfirm: () => void }) {
  const [confirming, setConfirming] = useState(false);
  if (!confirming) {
    return (
      <Button variant="ghost" size="sm" icon={Trash2} disabled={disabled} onClick={() => setConfirming(true)}>
        Delete
      </Button>
    );
  }
  return (
    <span className="flex items-center gap-2">
      <Button variant="ghost" size="sm" onClick={() => setConfirming(false)} disabled={loading}>
        Cancel
      </Button>
      <Button variant="danger" size="sm" icon={Trash2} loading={loading} onClick={onConfirm}>
        Delete plan
      </Button>
    </span>
  );
}

function SectionTitle({ children, count }: { children: string; count: number }) {
  return (
    <h2 className="mb-4 flex items-baseline gap-2 text-lg font-bold tracking-tight text-brand-ink">
      {children}
      <span className="text-sm font-semibold text-slate-400">{count}</span>
    </h2>
  );
}

function Weight({ value }: { value: number }) {
  return (
    <span className="flex gap-0.5" title={`Weight ${value} of 3`} aria-label={`Weight ${value} of 3`}>
      {[1, 2, 3].map((n) => (
        <span key={n} className={`h-1.5 w-3 rounded-full ${n <= value ? 'bg-brand' : 'bg-slate-200'}`} />
      ))}
    </span>
  );
}

function Skills({ competencies }: { competencies: Competency[] }) {
  return (
    <section>
      <SectionTitle count={competencies.length}>Skills they’ll test</SectionTitle>
      <div className="grid gap-3 sm:grid-cols-2">
        {competencies.map((c) => (
          <Expandable
            key={c.id}
            header={
              <>
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-brand-ink">{c.name}</p>
                  <Weight value={c.weight} />
                </div>
                <p className="mt-1 text-[13.5px] leading-relaxed text-slate-500">{c.description}</p>
              </>
            }
          >
            <blockquote className="border-l-2 border-brand/40 pl-3 text-[13px] italic text-slate-500">
              “{c.source_text}”
            </blockquote>
            <p className="mt-4 text-[11.5px] font-semibold uppercase tracking-wider text-slate-400">What good looks like</p>
            <ol className="mt-2 space-y-2">
              {[...c.rubric].sort((a, b) => b.score - a.score).map((level) => (
                <li key={level.score} className="flex gap-3 text-[13px]">
                  <span className="w-5 shrink-0 font-bold tabular-nums text-brand-text">{level.score}</span>
                  <span className="text-slate-600">
                    <span className="font-semibold text-brand-ink">{level.label}.</span> {level.indicator}
                  </span>
                </li>
              ))}
            </ol>
          </Expandable>
        ))}
      </div>
    </section>
  );
}

function Questions({ plan }: { plan: Plan }) {
  const skill = new Map(plan.competencies.map((c) => [c.id, c.name]));
  return (
    <section>
      <SectionTitle count={plan.questions.length}>Questions to expect</SectionTitle>
      <ol className="space-y-3">
        {plan.questions.map((q, i) => (
          <li key={q.id}>
            <Expandable
              header={
                <div className="flex gap-4">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-mist text-[13px] font-bold tabular-nums text-brand-text">
                    {i + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="text-[15px] font-medium leading-relaxed text-brand-ink">{q.text}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <Badge>{KIND_LABEL[q.kind]}</Badge>
                      {skill.get(q.competency_id) && (
                        <span className="text-[12.5px] text-slate-400">{skill.get(q.competency_id)}</span>
                      )}
                    </div>
                  </div>
                </div>
              }
            >
              <div className="pl-11">
                <p className="text-[11.5px] font-semibold uppercase tracking-wider text-slate-400">Why they ask</p>
                <p className="mt-1 text-[13.5px] leading-relaxed text-slate-600">{q.purpose}</p>
                {q.follow_ups.length > 0 && (
                  <>
                    <p className="mt-4 text-[11.5px] font-semibold uppercase tracking-wider text-slate-400">Likely follow-ups</p>
                    <ul className="mt-1.5 space-y-1.5">
                      {q.follow_ups.map((f) => (
                        <li key={f} className="flex gap-2 text-[13.5px] text-slate-600">
                          <span className="text-brand">→</span>
                          {f}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </Expandable>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Expandable({ header, children }: { header: React.ReactNode; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <Card className="overflow-hidden">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className={`flex w-full items-start gap-3 p-5 text-left transition hover:bg-brand-surface/60 ${focusRing} focus-visible:ring-inset focus-visible:ring-offset-0`}
      >
        <div className="min-w-0 flex-1">{header}</div>
        <ChevronDown
          className={`mt-1 h-4 w-4 shrink-0 text-slate-400 transition-transform duration-200 ${open ? 'rotate-180' : ''}`}
          aria-hidden
        />
      </button>
      {open && <div className="border-t border-brand-line px-5 pb-5 pt-4">{children}</div>}
    </Card>
  );
}
