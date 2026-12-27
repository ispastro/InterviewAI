'use client';

import { useState } from 'react';
import { CheckCircle2, ChevronRight, Target } from 'lucide-react';
import { focusRing } from './ui';

const skills = [
  {
    name: 'PostgreSQL',
    score: 3,
    quote: 'Adding an index cut processing time in half.',
    strength: 'You quantified the speed improvement.',
    coaching: 'Name the columns you indexed and explain how they matched the query.',
  },
  {
    name: 'Diagnostics',
    score: 4,
    quote: 'One database query took almost two seconds. It was scanning the entire orders table.',
    strength: 'You used traces to isolate the slow database query.',
    coaching: 'Explain how you confirmed the query used the new index after the change.',
  },
  {
    name: 'Monitoring',
    score: 2,
    quote: 'We set an alert for the age of the oldest order. That tells us how long someone’s actually waiting.',
    strength: 'You chose a signal that reflects how long customers wait.',
    coaching: 'Give the alert threshold and explain what the team does when it fires.',
  },
];

export function ScorecardMockup() {
  const [selected, setSelected] = useState(skills[0]);

  return (
    <article aria-label="Sample practice report" className="mx-auto max-w-xl overflow-hidden rounded-3xl border border-brand-line bg-white shadow-[0_16px_44px_-30px_rgba(8,54,64,0.28)] lg:grid lg:max-w-5xl lg:grid-cols-[0.95fr_1.05fr]">
      <div className="p-4 sm:p-8 lg:p-10">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold text-brand-text">Sample report</p>
            <h3 className="mt-1 text-lg font-bold tracking-tight sm:text-2xl">Backend engineer</h3>
          </div>
          <div role="img" aria-label="Overall score 3 out of 4" className="grid size-16 shrink-0 place-items-center rounded-full bg-[conic-gradient(#0A7B76_75%,#E1ECEA_0)] p-1 sm:size-20">
            <div className="grid size-full place-items-center rounded-full bg-white">
              <span className="text-lg font-bold sm:text-xl">3.0<span className="text-xs font-medium text-slate-500">/4</span></span>
            </div>
          </div>
        </div>
        <div role="group" aria-label="Explore skill ratings" className="mt-5 space-y-1 border-t border-brand-line pt-4">
          {skills.map((skill) => (
            <button
              key={skill.name}
              type="button"
              aria-pressed={selected === skill}
              aria-controls="sample-evidence"
              onClick={() => setSelected(skill)}
              className={`grid min-h-12 w-full grid-cols-[1.4fr_1fr_auto_auto] items-center gap-2 rounded-xl px-2 text-left text-[13px] font-semibold transition-colors sm:min-h-14 sm:gap-4 sm:px-4 sm:text-sm ${focusRing} ${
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
              <ChevronRight aria-hidden size={15} className={selected === skill ? 'rotate-90 lg:rotate-0' : 'opacity-30'} />
            </button>
          ))}
        </div>
      </div>

      <div id="sample-evidence" aria-live="polite" aria-atomic="true" className="grid items-center bg-gradient-to-br from-brand-deep to-[#06222d] p-5 text-white sm:p-8 lg:p-10">
        {/* Share a grid cell so the longest example sets the height at each screen width. */}
        {skills.map(skill => (
          <div
            key={skill.name}
            aria-hidden={skill !== selected}
            className={`col-start-1 row-start-1 space-y-5 ${skill !== selected ? 'invisible' : ''}`}
          >
            <div>
              <p className="text-sm font-semibold text-teal-200">{skill.name} · {skill.score}/4</p>
              <blockquote className="mt-3 text-lg font-semibold leading-snug tracking-tight sm:text-xl">
                “{skill.quote}”
              </blockquote>
            </div>
            <div className="space-y-4 border-t border-white/15 pt-5 text-sm leading-relaxed text-teal-50">
              <div className="flex gap-3">
                <CheckCircle2 size={18} aria-hidden className="mt-0.5 shrink-0 text-brand-bright" />
                <p><strong className="block text-white">What worked</strong>{skill.strength}</p>
              </div>
              <div className="flex gap-3">
                <Target size={18} aria-hidden className="mt-0.5 shrink-0 text-brand-bright" />
                <p><strong className="block text-white">Next time</strong>{skill.coaching}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </article>
  );
}
