import { Mic, MessageSquareQuote, Sparkles, Target, Zap } from 'lucide-react';

/** Live interview call: AI interviewer with live caption, flanked by feature cards. */
export function InterviewCallMockup() {
  return (
    <div className="relative mx-auto grid max-w-4xl items-center gap-6 md:grid-cols-[1fr_auto_1fr]">
      <FeatureNote
        icon={Sparkles}
        title="Adapts to every answer"
        text="Follow-up questions build on what the candidate actually said."
        side="left"
      />

      <div className="relative mx-auto">
        <div className="absolute -inset-6 rounded-[2.5rem] bg-gradient-to-b from-[#3DD6D0]/40 to-[#1FB5AD]/10 blur-2xl" />
        <div className="relative w-[280px] overflow-hidden rounded-[1.75rem] border-4 border-white bg-gradient-to-b from-[#0E4F5C] to-[#08343D] shadow-2xl">
          <div className="flex items-center justify-between px-4 pt-4 text-[10px] text-white/70">
            <span className="flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-red-400" /> Live · 12:48
            </span>
            <span>Senior Backend Engineer</span>
          </div>

          {/* AI interviewer orb */}
          <div className="flex flex-col items-center px-6 pb-5 pt-8">
            <div className="relative flex h-28 w-28 items-center justify-center">
              <span className="absolute inset-0 animate-ping rounded-full bg-[#3DD6D0]/20 [animation-duration:2.4s]" />
              <span className="absolute inset-2 rounded-full bg-[#3DD6D0]/20" />
              <span className="relative h-16 w-16 rounded-full bg-gradient-to-br from-[#3DD6D0] via-[#1FB5AD] to-[#0E6F6B] shadow-[0_0_40px_rgba(61,214,208,0.6)]" />
            </div>
            <p className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-[#3DD6D0]">AI interviewer</p>
            <p className="mt-2 text-center text-[13px] leading-relaxed text-white">
              &ldquo;You mentioned the queue backed up during the launch. What did you change so it couldn&rsquo;t happen again?&rdquo;
            </p>
          </div>

          <div className="mx-3 mb-3 rounded-2xl bg-white/10 p-3 backdrop-blur">
            <p className="text-[10px] font-medium text-white/60">Candidate · speaking</p>
            <div className="mt-2 flex h-6 items-end gap-[3px]">
              {[8, 14, 22, 12, 18, 24, 10, 16, 20, 9, 15, 21, 11, 17, 7, 13, 19, 10].map((h, i) => (
                <span key={i} className="w-1 rounded-full bg-[#3DD6D0]/80" style={{ height: `${h}px` }} />
              ))}
            </div>
          </div>
          <div className="flex justify-center pb-4">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white shadow-lg">
              <Mic className="h-4 w-4 text-[#0E4F5C]" />
            </span>
          </div>
        </div>
      </div>

      <FeatureNote
        icon={Target}
        title="Built from your job"
        text="Every question maps to a requirement or culture value you set."
        side="right"
      />
    </div>
  );
}

function FeatureNote({
  icon: Icon,
  title,
  text,
  side,
}: {
  icon: typeof Zap;
  title: string;
  text: string;
  side: 'left' | 'right';
}) {
  return (
    <div className={`relative flex items-center gap-4 ${side === 'left' ? 'md:flex-row' : 'md:flex-row-reverse'}`}>
      <div className="flex-1 rounded-2xl border border-slate-100 bg-white p-4 shadow-[0_10px_30px_-12px_rgba(15,27,31,0.15)]">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#E3F6F4]">
          <Icon className="h-4 w-4 text-[#0E6F6B]" />
        </span>
        <p className="mt-3 text-sm font-semibold text-[#0F1B1F]">{title}</p>
        <p className="mt-1 text-xs leading-relaxed text-slate-500">{text}</p>
      </div>
      <span className="hidden w-10 border-t-2 border-dashed border-[#9FDCD8] md:block" />
    </div>
  );
}

const rubric = [
  { label: 'System design', score: 4, of: 5 },
  { label: 'Incident ownership', score: 5, of: 5 },
  { label: 'Communication', score: 4, of: 5 },
  { label: 'Collaboration', score: 3, of: 5 },
];

/** Scorecard with rubric scores and the verbatim evidence behind them. */
export function ScorecardMockup() {
  return (
    <div className="relative">
      <div className="absolute inset-0 -rotate-2 rounded-[2rem] bg-gradient-to-br from-[#3DD6D0] to-[#1FB5AD] opacity-90" />
      <div className="relative rounded-[2rem] bg-gradient-to-br from-[#E3F6F4] to-white p-5 sm:p-7">
        <div className="rounded-2xl bg-white p-5 shadow-[0_20px_50px_-20px_rgba(14,79,92,0.35)]">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-[#3DD6D0] to-[#0E4F5C] text-xs font-bold text-white">
                AO
              </span>
              <div>
                <p className="text-sm font-semibold text-[#0F1B1F]">Amara Okafor</p>
                <p className="text-[11px] text-slate-500">Senior Backend Engineer · 34 min</p>
              </div>
            </div>
            <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">Advance</span>
          </div>

          <div className="mt-5 space-y-3">
            {rubric.map((r) => (
              <div key={r.label} className="flex items-center gap-3">
                <span className="w-36 text-xs text-slate-600">{r.label}</span>
                <div className="flex flex-1 gap-1">
                  {Array.from({ length: r.of }).map((_, i) => (
                    <span
                      key={i}
                      className={`h-2 flex-1 rounded-full ${i < r.score ? 'bg-gradient-to-r from-[#1FB5AD] to-[#3DD6D0]' : 'bg-slate-100'}`}
                    />
                  ))}
                </div>
                <span className="w-8 text-right text-xs font-bold text-[#0F1B1F]">
                  {r.score}/{r.of}
                </span>
              </div>
            ))}
          </div>

          <div className="mt-5 rounded-xl border border-[#D7ECEA] bg-[#F4FBFA] p-3.5">
            <p className="flex items-center gap-1.5 text-[11px] font-semibold text-[#0E6F6B]">
              <MessageSquareQuote className="h-3.5 w-3.5" /> Evidence · Incident ownership
            </p>
            <p className="mt-1.5 text-xs italic leading-relaxed text-slate-600">
              &ldquo;I wrote the postmortem the same night, added back-pressure to the consumer and a
              dashboard alert, and walked the on-call team through it the next morning.&rdquo;
            </p>
          </div>
        </div>

        <div className="absolute -bottom-5 -left-3 hidden rounded-xl bg-white px-4 py-3 shadow-xl sm:block">
          <p className="text-[10px] text-slate-500">Questions asked</p>
          <p className="text-lg font-bold text-[#0F1B1F]">11</p>
        </div>
        <div className="absolute -right-3 -top-4 hidden rounded-xl bg-white px-4 py-3 shadow-xl sm:block">
          <p className="text-[10px] text-slate-500">Rubric score</p>
          <p className="text-lg font-bold text-[#0F1B1F]">
            4.0<span className="text-xs text-slate-400">/5</span>
          </p>
        </div>
      </div>
    </div>
  );
}
