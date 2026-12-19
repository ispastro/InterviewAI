'use client';

import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FileUp, KeyRound, Sparkles, X } from 'lucide-react';
import { keysApi, plansApi, MIN_JOB_POST } from '@/lib/practice-api';
import { Button, ButtonLink, Card, ErrorNote, PageHeader, Spinner, errorMessage, focusRing } from '@/components/app/ui';

const DURATIONS = [15, 30, 45];
const PROGRESS = ['Reading the job post', 'Finding the skills it asks for', 'Writing your questions', 'Almost there'];

export default function NewPlanPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const keys = useQuery({ queryKey: ['keys'], queryFn: keysApi.list });

  const [jobPost, setJobPost] = useState('');
  const [cv, setCv] = useState('');
  const [showCv, setShowCv] = useState(false);
  const [duration, setDuration] = useState(30);

  const create = useMutation({
    mutationFn: () =>
      plansApi.create({ job_description: jobPost.trim(), cv_text: cv.trim() || null, duration_minutes: duration }),
    onSuccess: (plan) => {
      queryClient.invalidateQueries({ queryKey: ['plans'] });
      queryClient.setQueryData(['plan', plan.id], plan);
      router.push(`/plans/${plan.id}`);
    },
  });

  if (keys.isPending) return <Spinner />;
  if (keys.isError) return <ErrorNote>{errorMessage(keys.error)}</ErrorNote>;

  if (!keys.data.some((k) => k.status === 'active')) {
    return (
      <>
        <PageHeader title="New practice plan" back={{ href: '/dashboard', label: 'Plans' }} />
        <Card className="flex flex-col items-center px-6 py-14 text-center">
          <KeyRound className="h-8 w-8 text-brand-text" aria-hidden />
          <p className="mt-4 text-lg font-bold tracking-tight">Add your AI key first</p>
          <p className="mt-1.5 max-w-sm text-[15px] text-slate-500">Plans are written by the AI you connect. Groq and Gemini have free tiers.</p>
          <ButtonLink href="/keys" className="mt-6">
            Add a key
          </ButtonLink>
        </Card>
      </>
    );
  }

  const length = jobPost.trim().length;
  const short = length < MIN_JOB_POST;

  return (
    <>
      <PageHeader
        title="New practice plan"
        subtitle="Paste the job post. We’ll work out what they’ll ask you."
        back={{ href: '/dashboard', label: 'Plans' }}
      />

      {create.isPending ? (
        <Generating />
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!short) create.mutate();
          }}
          className="space-y-5"
        >
          <Card className="p-5 sm:p-6">
            <div className="flex items-baseline justify-between gap-3">
              <label htmlFor="job-post" className="font-semibold text-brand-ink">
                Job post
              </label>
              <span className={`text-[12.5px] tabular-nums ${short ? 'text-slate-400' : 'text-emerald-600'}`}>
                {short ? `${length} / ${MIN_JOB_POST} characters` : `${length.toLocaleString()} characters`}
              </span>
            </div>
            <textarea
              id="job-post"
              value={jobPost}
              onChange={(e) => setJobPost(e.target.value)}
              placeholder="Paste the full job description: the role, what you’ll do, what they’re looking for…"
              rows={12}
              maxLength={30000}
              autoFocus
              className={`mt-3 block w-full resize-y rounded-xl border-0 bg-brand-surface px-4 py-3.5 text-[15px] leading-relaxed text-brand-ink ring-1 ring-brand-line placeholder:text-slate-400 focus:bg-white focus:ring-2 focus:ring-brand ${focusRing}`}
            />
            <p className="mt-2 text-[13px] text-slate-500">The whole post works best, including the company’s values if it lists them.</p>
          </Card>

          <Card className="p-5 sm:p-6">
            {showCv ? (
              <CvField value={cv} onChange={setCv} onRemove={() => { setCv(''); setShowCv(false); }} />
            ) : (
              <button
                type="button"
                onClick={() => setShowCv(true)}
                className={`flex w-full items-center justify-between gap-3 rounded-lg text-left ${focusRing}`}
              >
                <span>
                  <span className="block font-semibold text-brand-ink">Add your CV</span>
                  <span className="block text-[13px] text-slate-500">Optional. Questions will dig into your own experience.</span>
                </span>
                <span className="text-sm font-semibold text-brand-text">Add</span>
              </button>
            )}
          </Card>

          <Card className="p-5 sm:p-6">
            <p id="duration-label" className="font-semibold text-brand-ink">
              Interview length
            </p>
            <div role="radiogroup" aria-labelledby="duration-label" className="mt-3 inline-flex rounded-xl bg-brand-surface p-1 ring-1 ring-brand-line">
              {DURATIONS.map((d) => (
                <button
                  key={d}
                  type="button"
                  role="radio"
                  aria-checked={duration === d}
                  onClick={() => setDuration(d)}
                  className={`h-9 rounded-lg px-4 text-sm font-semibold transition ${focusRing} ${
                    duration === d ? 'bg-white text-brand-deep shadow-sm ring-1 ring-brand-line' : 'text-slate-500 hover:text-brand-ink'
                  }`}
                >
                  {d} min
                </button>
              ))}
            </div>
          </Card>

          {create.isError && <ErrorNote>{errorMessage(create.error)}</ErrorNote>}

          <div className="flex flex-wrap items-center justify-end gap-3">
            {short && length > 0 && (
              <span className="text-[13px] text-slate-500">{MIN_JOB_POST - length} more characters needed</span>
            )}
            <Button type="submit" icon={Sparkles} disabled={short}>
              Build my plan
            </Button>
          </div>
        </form>
      )}
    </>
  );
}

function CvField({ value, onChange, onRemove }: { value: string; onChange: (v: string) => void; onRemove: () => void }) {
  const fileInput = useRef<HTMLInputElement>(null);
  const upload = useMutation({
    mutationFn: plansApi.extractText,
    onSuccess: (result) => onChange(result.text),
  });

  return (
    <div>
      <div className="flex items-center justify-between gap-3">
        <label htmlFor="cv" className="font-semibold text-brand-ink">
          Your CV <span className="font-normal text-slate-400">(optional)</span>
        </label>
        <div className="flex items-center gap-1">
          <Button type="button" variant="ghost" size="sm" icon={FileUp} loading={upload.isPending} onClick={() => fileInput.current?.click()}>
            Upload PDF or Word
          </Button>
          <Button type="button" variant="ghost" size="sm" onClick={onRemove} aria-label="Remove CV">
            <X className="h-4 w-4" aria-hidden />
          </Button>
        </div>
      </div>
      <input
        ref={fileInput}
        type="file"
        accept=".pdf,.docx,.txt"
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) upload.mutate(file);
          e.target.value = '';
        }}
      />
      <textarea
        id="cv"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Paste your CV, or upload it above"
        rows={7}
        className={`mt-3 block w-full resize-y rounded-xl border-0 bg-brand-surface px-4 py-3.5 text-[15px] leading-relaxed text-brand-ink ring-1 ring-brand-line placeholder:text-slate-400 focus:bg-white focus:ring-2 focus:ring-brand ${focusRing}`}
      />
      {upload.isError && <div className="mt-3"><ErrorNote>{errorMessage(upload.error, 'Couldn’t read that file. Try pasting the text instead.')}</ErrorNote></div>}
    </div>
  );
}

function Generating() {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setStep((s) => Math.min(s + 1, PROGRESS.length - 1)), 9000);
    return () => clearInterval(id);
  }, []);

  return (
    <Card className="flex flex-col items-center px-6 py-20 text-center">
      <div className="relative h-14 w-14">
        <span className="absolute inset-0 animate-ping rounded-full bg-brand/20" />
        <span className="relative flex h-14 w-14 items-center justify-center rounded-full bg-brand-deep text-white">
          <Sparkles className="h-6 w-6" aria-hidden />
        </span>
      </div>
      <p className="mt-6 text-lg font-bold tracking-tight" aria-live="polite">
        {PROGRESS[step]}…
      </p>
      <p className="mt-1.5 text-[15px] text-slate-500">This usually takes under a minute. Keep this tab open.</p>
      <ol className="mt-8 flex gap-1.5" aria-hidden>
        {PROGRESS.map((label, i) => (
          <li key={label} className={`h-1.5 w-10 rounded-full transition-colors duration-500 ${i <= step ? 'bg-brand' : 'bg-slate-200'}`} />
        ))}
      </ol>
    </Card>
  );
}
