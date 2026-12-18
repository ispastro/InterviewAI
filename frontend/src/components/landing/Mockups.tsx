import { CheckCircle2, MessageSquareQuote } from 'lucide-react';

const rubric = [
  { label: 'PostgreSQL', score: 3 },
  { label: 'Incident ownership', score: 4, cited: true },
  { label: 'REST API design', score: 3 },
  { label: 'Communication', score: 2 },
];

/** A practice report: the job's skills scored 1 to 4, with the answer behind a score. */
export function ScorecardMockup() {
  return (
    <div
      className="relative"
      role="img"
      aria-label="Sample practice report: four skills from the job scored out of four, with a quote from your answer as evidence."
    >
      <div aria-hidden className="absolute inset-10 rounded-full bg-[radial-gradient(closest-side,rgba(61,214,208,0.35),transparent)] blur-2xl" />
      <div aria-hidden className="relative rounded-[2rem] bg-white/60 p-3 ring-1 ring-brand-line backdrop-blur-sm sm:p-4">
        <div className="rounded-2xl bg-white p-5 shadow-[0_24px_60px_-28px_rgba(8,54,64,0.45)] ring-1 ring-slate-100">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-brand-bright to-brand-deep text-xs font-bold text-white">
                You
              </span>
              <div>
                <p className="text-sm font-semibold text-brand-ink">Practice report</p>
                <p className="text-[11px] text-slate-500">Senior Backend Engineer · 28 min</p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 ring-1 ring-inset ring-emerald-600/15">
              <CheckCircle2 className="h-3 w-3" /> Interview ready
            </span>
          </div>

          <div className="mt-5 space-y-3">
            {rubric.map((r) => (
              <div key={r.label} className="flex items-center gap-3">
                <span className={`w-36 text-xs ${r.cited ? 'font-semibold text-brand-ink' : 'text-slate-600'}`}>
                  {r.label}
                </span>
                <div className="flex flex-1 gap-1">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <span
                      key={i}
                      className={`h-2 flex-1 rounded-full ${i < r.score ? 'bg-gradient-to-r from-brand to-brand-bright' : 'bg-slate-100'}`}
                    />
                  ))}
                </div>
                <span className="w-8 text-right text-xs font-bold tabular-nums text-brand-ink">{r.score}/4</span>
              </div>
            ))}
          </div>

          <div className="relative mt-5 rounded-xl border border-brand-line bg-[#F4FBFA] p-4">
            <span className="absolute -top-2 left-4 h-4 w-4 rotate-45 border-l border-t border-brand-line bg-[#F4FBFA]" />
            <p className="flex items-center gap-1.5 text-[11px] font-semibold text-brand-text">
              <MessageSquareQuote className="h-3.5 w-3.5" /> Evidence for Incident ownership · 4/4
            </p>
            <p className="mt-1.5 text-[12.5px] leading-relaxed text-slate-700">
              &ldquo;I wrote the postmortem the same night, added{' '}
              <mark className="rounded bg-brand-bright/25 px-0.5 text-brand-ink">back-pressure to the consumer</mark> and a
              dashboard alert, and walked the on-call team through it the next morning.&rdquo;
            </p>
            <p className="mt-2 text-[10.5px] text-slate-500">Your answer to question 7 · 12:31</p>
          </div>
        </div>

        <div className="absolute -bottom-5 -left-4 hidden animate-float rounded-2xl bg-white px-4 py-3 shadow-[0_18px_40px_-16px_rgba(8,54,64,0.4)] ring-1 ring-slate-100 motion-reduce:animate-none sm:block">
          <p className="text-[10.5px] font-medium text-slate-500">Questions asked</p>
          <p className="text-xl font-bold tabular-nums text-brand-ink">8</p>
        </div>
        <div className="absolute -right-4 -top-5 hidden animate-float rounded-2xl bg-white px-4 py-3 shadow-[0_18px_40px_-16px_rgba(8,54,64,0.4)] ring-1 ring-slate-100 [animation-delay:1.5s] motion-reduce:animate-none sm:block">
          <p className="text-[10.5px] font-medium text-slate-500">Overall</p>
          <p className="text-xl font-bold tabular-nums text-brand-ink">
            3.0<span className="text-xs text-slate-400">/4</span>
          </p>
        </div>
      </div>
    </div>
  );
}
