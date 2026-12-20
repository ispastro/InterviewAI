'use client';

import { useEffect, useRef, useState } from 'react';
import { useParams } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Clock, Quote, Send, Square } from 'lucide-react';
import {
  interviewsApi,
  scoreLabel,
  type Interview,
  type InterviewFeedback,
  type InterviewTurn,
  type SkillFeedback,
} from '@/lib/practice-api';
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner, errorMessage, focusRing } from '@/components/app/ui';

export default function InterviewPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const interview = useQuery({ queryKey: ['interview', id], queryFn: () => interviewsApi.get(id) });

  const save = (fresh: Interview) => {
    queryClient.setQueryData(['interview', id], fresh);
    if (fresh.plan_id) queryClient.invalidateQueries({ queryKey: ['interviews', fresh.plan_id] });
  };
  const feedback = useMutation({ mutationFn: () => interviewsApi.feedback(id), onSuccess: save });

  // Feedback is written once, as soon as the interview is over.
  const status = interview.data?.status;
  const requested = useRef(false);
  useEffect(() => {
    if (status === 'finished' && !requested.current) {
      requested.current = true;
      feedback.mutate();
    }
  }, [status, feedback]);

  if (interview.isPending) return <Spinner />;
  if (interview.isError) {
    return (
      <>
        <PageHeader title="Interview not found" back={{ href: '/dashboard', label: 'Plans' }} />
        <ErrorNote>{errorMessage(interview.error, 'This interview doesn’t exist or was deleted.')}</ErrorNote>
      </>
    );
  }

  const data = interview.data;
  const back = data.plan_id ? { href: `/plans/${data.plan_id}`, label: 'Plan' } : { href: '/dashboard', label: 'Plans' };

  return (
    <>
      <PageHeader
        back={back}
        title={data.role_title}
        subtitle={[data.company, `${data.duration_minutes}-minute practice interview`].filter(Boolean).join(' · ')}
      />
      {data.status === 'in_progress' ? (
        <LiveInterview interview={data} onChange={save} />
      ) : (
        <>
          {data.status === 'scored' && data.feedback ? (
            <FeedbackView interview={data} feedback={data.feedback} />
          ) : feedback.isError ? (
            <div className="space-y-3">
              <ErrorNote>{errorMessage(feedback.error, 'Feedback could not be written.')}</ErrorNote>
              <Button onClick={() => feedback.mutate()} loading={feedback.isPending}>
                Try again
              </Button>
            </div>
          ) : (
            <Spinner label="Writing your feedback" />
          )}
          <Transcript turns={data.turns} />
        </>
      )}
    </>
  );
}

/* -------------------------------------------------------------- live */

function LiveInterview({ interview, onChange }: { interview: Interview; onChange: (i: Interview) => void }) {
  const [draft, setDraft] = useState('');
  const [confirmEnd, setConfirmEnd] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  const send = useMutation({
    mutationFn: (text: string) => interviewsApi.answer(interview.id, text, 'typed'),
    onSuccess: (fresh) => {
      setDraft('');
      onChange(fresh);
    },
  });
  const end = useMutation({ mutationFn: () => interviewsApi.end(interview.id), onSuccess: onChange });

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [interview.turns.length, send.isPending]);

  const submit = () => {
    const text = draft.trim();
    if (text && !send.isPending) send.mutate(text);
  };

  return (
    <div className="space-y-6">
      <Progress interview={interview} />

      <div className="space-y-5" aria-live="polite">
        {interview.turns.map((turn) => (
          <TurnView key={turn.seq} turn={turn} />
        ))}
        {send.isPending && (
          <>
            <Bubble who="you">{send.variables}</Bubble>
            <p className="text-[13.5px] text-slate-400">The interviewer is thinking…</p>
          </>
        )}
        <div ref={bottom} />
      </div>

      {send.isError && <ErrorNote>{errorMessage(send.error, 'Your answer wasn’t sent. Please try again.')}</ErrorNote>}
      {end.isError && <ErrorNote>{errorMessage(end.error)}</ErrorNote>}

      <Card className="p-4">
        <label htmlFor="answer" className="sr-only">
          Your answer
        </label>
        <textarea
          id="answer"
          rows={5}
          value={draft}
          disabled={send.isPending}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder="Type your answer as you would say it…"
          className={`w-full resize-y rounded-xl bg-brand-surface p-3.5 text-[15px] leading-relaxed outline-none placeholder:text-slate-400 ${focusRing}`}
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            {confirmEnd ? (
              <>
                <span className="text-[13px] text-slate-500">End now and get feedback?</span>
                <Button variant="danger" size="sm" loading={end.isPending} onClick={() => end.mutate()}>
                  End interview
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setConfirmEnd(false)}>
                  Keep going
                </Button>
              </>
            ) : (
              <Button variant="ghost" size="sm" icon={Square} disabled={send.isPending} onClick={() => setConfirmEnd(true)}>
                End early
              </Button>
            )}
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-[12px] text-slate-400 sm:inline">Ctrl + Enter to send</span>
            <Button icon={Send} loading={send.isPending} disabled={!draft.trim()} onClick={submit}>
              Send answer
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}

function Progress({ interview }: { interview: Interview }) {
  const [now, setNow] = useState(() => Date.now());
  const [loadedAt] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const elapsed = interview.elapsed_seconds + Math.max(0, (now - loadedAt) / 1000);
  const total = interview.duration_minutes * 60;
  const left = Math.max(0, total - elapsed);
  const minutes = Math.floor(left / 60);
  const seconds = Math.floor(left % 60);
  const step = Math.min(interview.question_index + 1, interview.question_count);

  return (
    <div className="flex items-center justify-between gap-4 rounded-2xl bg-white px-5 py-3.5 ring-1 ring-brand-line">
      <div className="flex min-w-0 flex-1 items-center gap-3">
        <span className="shrink-0 text-[13.5px] font-semibold">
          Question {step} of {interview.question_count}
        </span>
        <div className="h-1.5 max-w-xs flex-1 overflow-hidden rounded-full bg-brand-mist" aria-hidden>
          <div
            className="h-full rounded-full bg-brand-deep transition-all"
            style={{ width: `${((step - 1) / interview.question_count) * 100}%` }}
          />
        </div>
      </div>
      <span className="inline-flex items-center gap-1.5 text-[13.5px] tabular-nums text-slate-500">
        <Clock className="h-4 w-4" aria-hidden />
        {minutes}:{seconds.toString().padStart(2, '0')} left
      </span>
    </div>
  );
}

/* -------------------------------------------------------- transcript */

function Bubble({ who, children }: { who: 'ai' | 'you'; children: React.ReactNode }) {
  return who === 'ai' ? (
    <div className="max-w-[85%]">
      <p className="mb-1 text-[12px] font-semibold uppercase tracking-wider text-brand-text">Interviewer</p>
      <div className="rounded-2xl rounded-tl-md bg-white px-4 py-3 text-[15px] leading-relaxed ring-1 ring-brand-line">
        {children}
      </div>
    </div>
  ) : (
    <div className="ml-auto max-w-[85%]">
      <p className="mb-1 text-right text-[12px] font-semibold uppercase tracking-wider text-slate-400">You</p>
      <div className="whitespace-pre-wrap rounded-2xl rounded-tr-md bg-brand-deep px-4 py-3 text-[15px] leading-relaxed text-white">
        {children}
      </div>
    </div>
  );
}

function TurnView({ turn }: { turn: InterviewTurn }) {
  return (
    <>
      <Bubble who="ai">{turn.ai_text}</Bubble>
      {turn.answer && <Bubble who="you">{turn.answer}</Bubble>}
    </>
  );
}

function Transcript({ turns }: { turns: InterviewTurn[] }) {
  return (
    <details className="mt-10 rounded-2xl bg-white ring-1 ring-brand-line">
      <summary className={`cursor-pointer rounded-2xl px-5 py-4 text-[14.5px] font-semibold ${focusRing}`}>
        Transcript
      </summary>
      <div className="space-y-5 px-5 pb-6">
        {turns.map((turn) => (
          <TurnView key={turn.seq} turn={turn} />
        ))}
      </div>
    </details>
  );
}

/* ---------------------------------------------------------- feedback */

const ENDED: Record<string, string> = {
  completed: 'You answered every question.',
  time_up: 'The interview ran out of time.',
  ended_early: 'You ended the interview early.',
};

function FeedbackView({ interview, feedback }: { interview: Interview; feedback: InterviewFeedback }) {
  return (
    <div className="space-y-8">
      <div className="rounded-2xl bg-gradient-to-br from-brand-deeper to-brand-deep p-6 text-white">
        <p className="text-[13px] font-semibold uppercase tracking-wider text-white/60">Overall</p>
        <p className="mt-1 text-2xl font-bold tracking-tight">
          {scoreLabel(interview.overall_score)}
          {interview.overall_score !== null && (
            <span className="ml-2 text-base font-medium text-white/60">{interview.overall_score.toFixed(1)} / 4</span>
          )}
        </p>
        <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-white/85">{feedback.summary}</p>
        {interview.ended_reason && <p className="mt-3 text-[13px] text-white/55">{ENDED[interview.ended_reason]}</p>}
      </div>

      {(feedback.strengths.length > 0 || feedback.next_steps.length > 0) && (
        <div className="grid gap-4 sm:grid-cols-2">
          <ListCard title="What went well" items={feedback.strengths} />
          <ListCard title="What to practise next" items={feedback.next_steps} />
        </div>
      )}

      <section>
        <h2 className="mb-3 text-[13px] font-semibold uppercase tracking-wider text-slate-500">Skill by skill</h2>
        <div className="space-y-3">
          {feedback.skills.map((skill) => (
            <SkillCard key={skill.id} skill={skill} />
          ))}
        </div>
      </section>

      <p className="text-[12.5px] text-slate-400">
        Scored by {interview.model} · {(interview.input_tokens + interview.output_tokens).toLocaleString()} tokens on
        your key. Practice feedback from an AI: use it as a guide, not a verdict.
      </p>
    </div>
  );
}

function ListCard({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <Card className="p-5">
      <h3 className="text-[14.5px] font-semibold">{title}</h3>
      <ul className="mt-2.5 space-y-2">
        {items.map((item) => (
          <li key={item} className="flex gap-2 text-[14.5px] leading-relaxed text-slate-600">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden />
            {item}
          </li>
        ))}
      </ul>
    </Card>
  );
}

function SkillCard({ skill }: { skill: SkillFeedback }) {
  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-[15.5px] font-semibold">{skill.name}</h3>
        {skill.level ? (
          <div className="flex items-center gap-2">
            <Badge tone="brand">{skill.level_label ?? `Level ${skill.level}`}</Badge>
            <span className="flex gap-1" aria-label={`Level ${skill.level} of 4`}>
              {[1, 2, 3, 4].map((n) => (
                <span key={n} className={`h-2 w-5 rounded-full ${n <= skill.level! ? 'bg-brand-deep' : 'bg-brand-mist'}`} />
              ))}
            </span>
          </div>
        ) : (
          <Badge>Not enough evidence</Badge>
        )}
      </div>
      {skill.quotes.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {skill.quotes.map((quote) => (
            <li key={quote} className="flex gap-2 text-[14px] italic leading-relaxed text-slate-500">
              <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />“{quote}”
            </li>
          ))}
        </ul>
      )}
      {skill.went_well && (
        <p className="mt-3 text-[14.5px] leading-relaxed">
          <span className="font-semibold">Went well: </span>
          {skill.went_well}
        </p>
      )}
      {skill.to_improve && (
        <p className="mt-1.5 text-[14.5px] leading-relaxed">
          <span className="font-semibold">To improve: </span>
          {skill.to_improve}
        </p>
      )}
    </Card>
  );
}
