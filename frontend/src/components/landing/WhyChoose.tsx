'use client';

import { useState } from 'react';
import { Bot } from 'lucide-react';

const reasons = [
  {
    title: 'Structured and fair',
    text: 'Every candidate for a role gets the same competencies, the same rubric and the same standard, so decisions rest on comparable evidence instead of gut feel.',
  },
  {
    title: 'Tailored to your job and culture',
    text: 'Add the requirements and the values your team lives by. The interview plan probes both, and follows up on what each candidate actually says.',
  },
  {
    title: 'Evidence, not black-box scores',
    text: 'Every score cites the candidate’s own words. When the AI is unsure, the interview goes to your human review queue instead of guessing.',
  },
  {
    title: 'Private and compliant by design',
    text: 'Each company’s data is isolated in the database, every action is audit-logged, and we never analyse faces or emotions.',
  },
];

const transcript = [
  { from: 'ai', text: 'Tell me about a production incident you owned from start to finish.' },
  { from: 'candidate', text: 'Our payment queue backed up during a launch. I led the response and we recovered in about forty minutes.' },
  { from: 'ai', text: 'What did you change afterwards so it couldn’t happen again?' },
  { from: 'candidate', text: 'I added back-pressure to the consumer, an alert on queue depth, and wrote the postmortem that night.' },
  { from: 'ai', text: 'Your values mention “ownership”. How did you bring the rest of the team along?' },
] as const;

export function WhyChoose() {
  const [open, setOpen] = useState(0);

  return (
    <div className="grid items-start gap-10 lg:grid-cols-2">
      <div className="divide-y divide-slate-200 border-y border-slate-200">
        {reasons.map((reason, i) => {
          const active = open === i;
          return (
            <button
              key={reason.title}
              type="button"
              onClick={() => setOpen(i)}
              className="block w-full py-5 text-left"
              aria-expanded={active}
            >
              <div className="flex items-baseline gap-4">
                <span className={`text-sm font-bold ${active ? 'text-[#1FB5AD]' : 'text-slate-400'}`}>
                  {String(i + 1).padStart(2, '0')}.
                </span>
                <span className={`text-lg font-semibold ${active ? 'text-[#0F1B1F]' : 'text-slate-500'}`}>
                  {reason.title}
                </span>
              </div>
              <div
                className={`grid transition-all duration-300 ${active ? 'mt-2 grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'}`}
              >
                <p className="overflow-hidden pl-10 text-sm leading-relaxed text-slate-600">{reason.text}</p>
              </div>
            </button>
          );
        })}
      </div>

      <div className="rounded-3xl bg-gradient-to-b from-[#EEF8F7] to-white p-5 sm:p-6">
        <div className="mb-4 flex items-center justify-between">
          <p className="text-xs font-semibold text-[#0E4F5C]">Interview transcript</p>
          <span className="rounded-full bg-white px-2.5 py-1 text-[10px] font-medium text-slate-500 shadow-sm">
            Senior Backend Engineer
          </span>
        </div>
        <div className="space-y-3">
          {transcript.map((m, i) =>
            m.from === 'ai' ? (
              <div key={i} className="flex items-start gap-2">
                <span className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#1FB5AD]">
                  <Bot className="h-3.5 w-3.5 text-white" />
                </span>
                <p className="max-w-[85%] rounded-2xl rounded-tl-sm bg-[#0E4F5C] px-4 py-2.5 text-[13px] leading-relaxed text-white">
                  {m.text}
                </p>
              </div>
            ) : (
              <div key={i} className="flex justify-end">
                <p className="max-w-[85%] rounded-2xl rounded-tr-sm border border-slate-100 bg-white px-4 py-2.5 text-[13px] leading-relaxed text-slate-700 shadow-sm">
                  {m.text}
                </p>
              </div>
            ),
          )}
          <div className="flex items-center gap-1.5 pl-8 pt-1">
            {[0, 1, 2].map((d) => (
              <span
                key={d}
                className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#1FB5AD]"
                style={{ animationDelay: `${d * 150}ms` }}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
