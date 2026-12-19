import { Check, KeyRound, Sparkles } from 'lucide-react';
import type { ReactNode } from 'react';

/** Three steps, each shown as the product rather than an icon. */
const steps: { title: string; text: string; artifact: ReactNode }[] = [
  { title: 'Add your AI key', text: 'Any major provider.', artifact: <KeyCard /> },
  { title: 'Paste the job', text: 'Questions match the role.', artifact: <JobCard /> },
  { title: 'Practise', text: 'Answer out loud. Get scored.', artifact: <PracticeCard /> },
];

export function HowItWorks() {
  return (
    <ol className="grid gap-10 md:grid-cols-3 md:gap-6">
      {steps.map((step, i) => (
        <li key={step.title} className="group">
          <div aria-hidden className="h-[188px] overflow-hidden rounded-xl bg-white p-4 ring-1 ring-brand-ink/[0.08] transition duration-300 ease-out group-hover:-translate-y-1 group-hover:shadow-[0_24px_40px_-24px_rgba(8,54,64,0.45)] group-hover:ring-brand/40 motion-reduce:transition-none motion-reduce:group-hover:translate-y-0">
            {step.artifact}
          </div>
          <p className="mt-6 font-mono text-[11px] font-medium tracking-[0.2em] text-slate-400 transition-colors group-hover:text-brand-text">
            {String(i + 1).padStart(2, '0')}
          </p>
          <h3 className="mt-2 text-lg font-semibold tracking-tight text-brand-ink">{step.title}</h3>
          <p className="mt-1.5 text-[15px] leading-relaxed text-slate-500">{step.text}</p>
        </li>
      ))}
    </ol>
  );
}

function KeyCard() {
  const providers = ['OpenAI', 'Anthropic', 'Groq', 'Gemini', 'OpenRouter'];
  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap gap-1">
        {providers.map((p) => (
          <span
            key={p}
            className={`rounded px-1.5 py-0.5 text-[10.5px] ${
              p === 'Anthropic' ? 'bg-brand-ink font-semibold text-white' : 'text-slate-600 ring-1 ring-slate-200'
            }`}
          >
            {p}
          </span>
        ))}
      </div>
      <div className="mt-3 flex items-center gap-2 rounded-md px-2.5 py-2 ring-1 ring-slate-200">
        <KeyRound className="h-3.5 w-3.5 text-slate-400" />
        <span className="font-mono text-[11px] tracking-wider text-slate-500">sk-ant-••••••••••3f9a</span>
      </div>
      <p className="mt-auto flex items-center gap-1.5 text-[11px] font-medium text-emerald-700">
        <Check className="h-3.5 w-3.5" /> Key works · claude-sonnet-5-5
      </p>
    </div>
  );
}

function JobCard() {
  return (
    <div className="flex h-full flex-col">
      <div className="space-y-1.5 rounded-md bg-slate-50 p-2.5 ring-1 ring-slate-200">
        <span className="block h-1.5 w-11/12 rounded-full bg-slate-200" />
        <span className="block h-1.5 w-4/5 rounded-full bg-slate-200" />
        <span className="block h-1.5 w-2/3 rounded-full bg-slate-200" />
      </div>
      <p className="mt-3 flex items-center gap-1 text-[10.5px] font-medium text-slate-400">
        <Sparkles className="h-3 w-3 text-brand" /> Found in the posting
      </p>
      <div className="mt-1.5 flex flex-wrap gap-1">
        {['Python', 'PostgreSQL', 'REST APIs', 'Kubernetes', 'Ownership'].map((t) => (
          <span key={t} className="rounded bg-brand-mist px-1.5 py-0.5 text-[10.5px] font-medium text-brand-text">
            {t}
          </span>
        ))}
      </div>
    </div>
  );
}

function PracticeCard() {
  return (
    <div className="flex h-full flex-col">
      <p className="text-[10.5px] font-medium text-slate-400">Question 3 of 8</p>
      <p className="mt-1.5 text-[12px] leading-snug text-brand-ink">
        &ldquo;How did you find the slow query, and how did you know the fix worked?&rdquo;
      </p>
      <div className="mt-auto space-y-1.5">
        <div className="flex justify-between text-[10.5px]">
          <span className="text-slate-500">PostgreSQL</span>
          <span className="font-semibold tabular-nums text-brand-ink">3 / 4</span>
        </div>
        <div className="flex gap-1">
          {[0, 1, 2, 3].map((i) => (
            <span key={i} className={`h-1.5 flex-1 rounded-full ${i < 3 ? 'bg-brand' : 'bg-slate-100'}`} />
          ))}
        </div>
      </div>
    </div>
  );
}
