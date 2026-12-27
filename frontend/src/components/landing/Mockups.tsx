'use client';

import { useState } from 'react';
import { ArrowUpRight, ChevronRight, MessageSquareQuote } from 'lucide-react';
import { focusRing } from './ui';

const skills = [
  {
    name: 'PostgreSQL',
    score: 3,
    quote: 'Adding an index cut response time in half.',
    coaching: 'You measured the impact. Explain which columns you indexed and why they matched the query.',
  },
  {
    name: 'Diagnostics',
    score: 4,
    quote: 'Our traces showed it took up most of each request.',
    coaching: 'You used traces to isolate the bottleneck. Keep that detail and name the tool you used.',
  },
  {
    name: 'Monitoring',
    score: 2,
    quote: 'We added a load test before releases and an alert for the age of the oldest order.',
    coaching: 'You chose a useful signal. Add the alert threshold and explain what the team does when it fires.',
  },
];

export function ScorecardMockup() {
  const [selected, setSelected] = useState(skills[0]);

  return (
    <article aria-label="Sample practice report" className="mx-auto max-w-xl overflow-hidden rounded-3xl border border-brand-line bg-white shadow-[0_24px_60px_-32px_rgba(8,54,64,0.32)]">
      <div className="flex items-center justify-between gap-3 bg-gradient-to-br from-brand-deep to-[#062831] p-5 text-white sm:px-7">
        <div>
          <p className="text-xs font-semibold text-teal-200">Sample report</p>
          <h3 className="mt-1 text-lg font-bold tracking-tight text-white sm:text-xl">Backend engineer</h3>
        </div>
        <div aria-label="Overall score 3 out of 4" className="grid size-16 shrink-0 place-items-center rounded-full bg-[conic-gradient(#5ce5d7_75%,#ffffff26_0)] p-1">
          <div className="grid size-full place-items-center rounded-full bg-brand-deeper">
            <span className="text-lg font-bold">3.0<span className="text-xs font-medium text-teal-100">/4</span></span>
          </div>
        </div>
      </div>

      <div className="p-3 sm:p-5">
        <div role="group" aria-label="Explore skill ratings" className="space-y-1">
          {skills.map((skill) => (
            <button
              key={skill.name}
              type="button"
              aria-pressed={selected === skill}
              aria-controls="sample-evidence"
              onClick={() => setSelected(skill)}
              className={`grid min-h-12 w-full grid-cols-[1.4fr_1fr_auto_auto] items-center gap-2 rounded-xl px-2 text-left text-[13px] font-semibold transition-colors sm:gap-4 sm:px-4 sm:text-sm ${focusRing} ${
                selected === skill ? 'bg-brand-mist text-brand-deep' : 'text-slate-600 hover:bg-brand-surface'
              }`}
            >
              {skill.name}
              <span aria-hidden className="flex gap-1">
                {[1, 2, 3, 4].map(level => (
                  <span key={level} className={`h-1.5 flex-1 rounded-full ${level <= skill.score ? 'bg-brand-text' : 'bg-slate-200'}`} />
                ))}
              </span>
              <span className="tabular-nums">{skill.score}/4</span>
              <ChevronRight aria-hidden size={15} className={`motion-safe:transition-transform ${selected === skill ? 'rotate-90' : ''}`} />
            </button>
          ))}
        </div>
        <div id="sample-evidence" aria-live="polite" aria-atomic="true" className="mt-3 rounded-2xl border border-brand-line p-4 sm:p-5">
          <p className="flex items-center gap-2 text-xs font-bold text-brand-text">
            <MessageSquareQuote size={15} aria-hidden /> Your answer · {selected.name}
          </p>
          <blockquote className="mt-2 text-sm font-medium leading-relaxed sm:min-h-12">
            “{selected.quote}”
          </blockquote>
          <p className="mt-4 flex items-center gap-2 border-t border-brand-line pt-4 text-xs font-bold text-brand-deep">
            <ArrowUpRight size={15} aria-hidden /> Next time
          </p>
          <p className="mt-2 text-sm leading-relaxed text-slate-600">{selected.coaching}</p>
        </div>
      </div>
    </article>
  );
}
