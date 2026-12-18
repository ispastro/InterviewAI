'use client';

import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ArrowRight, Building2, EyeOff, ListChecks, ScrollText, UserCheck } from 'lucide-react';
import { focusRing } from './ui';
import { BrandMark } from './icons';

const reasons = [
  {
    title: 'Structured and fair',
    text: 'Every candidate for a role gets the same competencies, the same rubric and the same standard. Decisions rest on comparable evidence, not gut feel.',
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
    text: 'Each company’s data is isolated in the database, changes to roles, candidates and team members are recorded, and we never analyse faces, voices or emotions.',
  },
];

/**
 * A self-advancing feature story: each reason owns a track that fills while it
 * is shown, then hands over to the next. It runs only while on screen, pauses on
 * hover or focus, stops for good once the reader picks a reason, and never runs
 * under reduced motion (no animationend fires when the animation is off).
 */
export function WhyChoose() {
  const [active, setActive] = useState(0);
  const [auto, setAuto] = useState(true);
  const [inView, setInView] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const tabs = useRef<Array<HTMLButtonElement | null>>([]);

  useEffect(() => {
    const el = root.current;
    if (!el) return;
    const observer = new IntersectionObserver(([entry]) => setInView(entry.isIntersecting), { threshold: 0.4 });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const choose = (i: number) => {
    setAuto(false);
    setActive(i);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLButtonElement>, i: number) => {
    const keys: Record<string, number> = {
      ArrowDown: (i + 1) % reasons.length,
      ArrowRight: (i + 1) % reasons.length,
      ArrowUp: (i - 1 + reasons.length) % reasons.length,
      ArrowLeft: (i - 1 + reasons.length) % reasons.length,
      Home: 0,
      End: reasons.length - 1,
    };
    if (!(e.key in keys)) return;
    e.preventDefault();
    const next = keys[e.key];
    choose(next);
    tabs.current[next]?.focus();
  };

  return (
    <div ref={root} className="grid items-start gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16">
      <div
        role="tablist"
        aria-label="Reasons to choose InterviewMe"
        aria-orientation="vertical"
        className="group/why"
      >
        {reasons.map((reason, i) => {
          const selected = active === i;
          return (
            <button
              key={reason.title}
              ref={(el) => {
                tabs.current[i] = el;
              }}
              id={`why-tab-${i}`}
              role="tab"
              type="button"
              aria-selected={selected}
              aria-controls="why-panel"
              tabIndex={selected ? 0 : -1}
              onClick={() => choose(i)}
              onKeyDown={(e) => onKeyDown(e, i)}
              className={`group relative flex w-full gap-5 rounded-r-2xl py-6 pl-7 pr-4 text-left transition-colors duration-300 ${focusRing} ${
                selected ? '' : 'hover:bg-white/70'
              }`}
            >
              {/* Track */}
              <span aria-hidden className="absolute inset-y-0 left-0 w-[2px] bg-brand-line">
                {selected && (
                  <span
                    key={`${i}-${auto}`}
                    onAnimationEnd={() => setActive((i + 1) % reasons.length)}
                    className={`absolute inset-0 origin-top bg-gradient-to-b from-brand-bright to-brand-text ${
                      auto
                        ? `why-fill group-hover/why:[animation-play-state:paused] group-focus-within/why:[animation-play-state:paused] ${
                            inView ? '' : '[animation-play-state:paused]'
                          }`
                        : ''
                    }`}
                  />
                )}
              </span>

              <span
                className={`pt-1.5 font-mono text-xs font-medium tabular-nums transition-colors duration-300 ${
                  selected ? 'text-brand-text' : 'text-slate-400'
                }`}
               
              >
                {String(i + 1).padStart(2, '0')}
              </span>

              <span className="min-w-0 flex-1">
                <span
                  className={`flex items-center justify-between gap-4 text-xl font-semibold tracking-[-0.02em] transition-colors duration-300 sm:text-[1.35rem] ${
                    selected ? 'text-brand-ink' : 'text-slate-400 group-hover:text-slate-600'
                  }`}
                >
                  {reason.title}
                  <ArrowRight
                    aria-hidden
                    className={`h-4 w-4 shrink-0 transition duration-300 ${
                      selected ? 'opacity-0' : '-translate-x-1 opacity-0 group-hover:translate-x-0 group-hover:opacity-100'
                    }`}
                  />
                </span>
                <span
                  className={`grid transition-[grid-template-rows,opacity] duration-500 ease-out ${
                    selected ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'
                  }`}
                >
                  <span className="block overflow-hidden">
                    <span className="block pt-3 text-[15px] leading-relaxed text-slate-600">{reason.text}</span>
                  </span>
                </span>
              </span>
            </button>
          );
        })}
      </div>

      <div
        id="why-panel"
        role="tabpanel"
        aria-labelledby={`why-tab-${active}`}
        className="relative min-h-[430px] rounded-[1.75rem] bg-gradient-to-b from-brand-mist to-white p-5 ring-1 ring-brand-line sm:p-7"
      >
        <AnimatePresence mode="wait">
          <motion.div
            key={active}
            initial={{ opacity: 0, y: 10, scale: 0.99 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, transition: { duration: 0.16 } }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          >
            {panels[active]}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}

function PanelTitle({ children, note }: { children: ReactNode; note: string }) {
  return (
    <div className="mb-5 flex items-center justify-between">
      <p className="text-sm font-semibold text-brand-deep">{children}</p>
      <span className="rounded-full bg-white px-2.5 py-1 text-[11px] font-medium text-slate-500 ring-1 ring-brand-line">{note}</span>
    </div>
  );
}

const compared = [
  { name: 'Amara O.', scores: [4, 5, 4, 3] },
  { name: 'Daniel M.', scores: [3, 3, 4, 3] },
  { name: 'Sofia R.', scores: [5, 4, 3, 4] },
];
const rubricHeads = ['System design', 'Ownership', 'Communication', 'Collaboration'];

const panels: ReactNode[] = [
  <div key="fair">
    <PanelTitle note="Same rubric · same scale">Candidates, compared like for like</PanelTitle>
    <div className="overflow-hidden rounded-2xl bg-white ring-1 ring-slate-100">
      <div className="grid grid-cols-[1.1fr_repeat(4,1fr)] gap-2 border-b border-slate-100 px-4 py-3 text-[11px] font-semibold text-slate-500">
        <span>Candidate</span>
        {rubricHeads.map((h) => (
          <span key={h} className="truncate text-center">
            {h}
          </span>
        ))}
      </div>
      {compared.map((c) => (
        <div key={c.name} className="grid grid-cols-[1.1fr_repeat(4,1fr)] items-center gap-2 px-4 py-3.5 text-sm">
          <span className="font-semibold text-brand-ink">{c.name}</span>
          {c.scores.map((s, i) => (
            <span key={i} className="flex justify-center">
              <span
                className={`flex h-8 w-8 items-center justify-center rounded-lg text-[13px] font-bold tabular-nums ${
                  s >= 4 ? 'bg-brand-mist text-brand-text' : 'bg-slate-50 text-slate-600'
                }`}
              >
                {s}
              </span>
            </span>
          ))}
        </div>
      ))}
    </div>
    <div className="mt-4 flex items-center gap-2 rounded-xl bg-white px-4 py-3 text-[13px] text-slate-600 ring-1 ring-slate-100">
      <ListChecks className="h-4 w-4 text-brand-text" aria-hidden />
      Every score uses the same behaviour-anchored rubric for this role.
    </div>
  </div>,

  <div key="tailored">
    <PanelTitle note="Generated in seconds">From your job to an interview plan</PanelTitle>
    <div className="grid gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
      <div className="space-y-3 rounded-2xl bg-white p-4 ring-1 ring-slate-100">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">You provide</p>
        <div className="flex flex-wrap gap-1.5">
          {['Go or Python', 'PostgreSQL', 'Event queues', 'On-call'].map((t) => (
            <span key={t} className="rounded-md bg-slate-50 px-2 py-1 text-xs font-medium text-slate-700 ring-1 ring-slate-200/70">
              {t}
            </span>
          ))}
        </div>
        <div className="flex flex-wrap gap-1.5">
          {['Ownership', 'Candour', 'Craft'].map((t) => (
            <span key={t} className="rounded-md bg-brand-mist px-2 py-1 text-xs font-semibold text-brand-text">
              {t}
            </span>
          ))}
        </div>
      </div>
      <ArrowRight className="mx-auto h-5 w-5 rotate-90 text-brand sm:rotate-0" aria-hidden />
      <div className="rounded-2xl bg-brand-deep p-4 text-white">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-white/60">Interview plan</p>
        <ol className="mt-2 space-y-2 text-[13px]">
          {['Distributed systems · 3 questions', 'Data modelling · 2 questions', 'Incident ownership · 2 questions', 'Candour in feedback · 2 questions'].map(
            (t, i) => (
              <li key={t} className="flex gap-2">
                <span className="tabular-nums text-brand-bright">{i + 1}.</span> {t}
              </li>
            ),
          )}
        </ol>
      </div>
    </div>
    <p className="mt-4 text-[13px] text-slate-600">Review and edit the plan before any candidate sees it.</p>
  </div>,

  <div key="evidence">
    <PanelTitle note="Senior Backend Engineer">Interview transcript</PanelTitle>
    <div className="space-y-3">
      <AiBubble>Tell me about a production incident you owned from start to finish.</AiBubble>
      <CandidateBubble>
        Our payment queue backed up during a launch. I led the response and we recovered in about forty minutes.
      </CandidateBubble>
      <AiBubble>What did you change afterwards so it couldn&rsquo;t happen again?</AiBubble>
      <CandidateBubble highlight>
        I added back-pressure to the consumer, an alert on queue depth, and wrote the postmortem that night.
      </CandidateBubble>
      <div className="flex justify-end">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-deep px-3 py-1 text-[11px] font-semibold text-white">
          <UserCheck className="h-3 w-3" aria-hidden /> Cited as evidence · Incident ownership 5/5
        </span>
      </div>
    </div>
  </div>,

  <div key="private">
    <PanelTitle note="Append-only">Audit log · Acme Hiring</PanelTitle>
    <ul className="space-y-2">
      {[
        ['Hana T.', 'created job', 'Senior Backend Engineer', '09:12'],
        ['Hana T.', 'invited', '14 candidates', '09:20'],
        ['AI interviewer', 'flagged for review', 'Daniel M. · low confidence', '11:47'],
        ['Yonas K.', 'reviewed', 'Daniel M. · advanced', '13:05'],
      ].map(([who, what, target, time]) => (
        <li key={time} className="flex items-center gap-3 rounded-xl bg-white px-4 py-3 text-[13px] ring-1 ring-slate-100">
          <ScrollText className="h-4 w-4 shrink-0 text-brand-text" aria-hidden />
          <span className="min-w-0 flex-1 truncate text-slate-600">
            <span className="font-semibold text-brand-ink">{who}</span> {what} <span className="text-brand-ink">{target}</span>
          </span>
          <span className="tabular-nums text-xs text-slate-400">{time}</span>
        </li>
      ))}
    </ul>
    <div className="mt-4 grid gap-2 sm:grid-cols-2">
      <div className="flex items-center gap-2 rounded-xl bg-white px-4 py-3 text-[13px] font-medium text-slate-700 ring-1 ring-slate-100">
        <Building2 className="h-4 w-4 text-brand-text" aria-hidden /> Data isolated per company
      </div>
      <div className="flex items-center gap-2 rounded-xl bg-white px-4 py-3 text-[13px] font-medium text-slate-700 ring-1 ring-slate-100">
        <EyeOff className="h-4 w-4 text-brand-text" aria-hidden /> No face or emotion analysis
      </div>
    </div>
  </div>,
];

function AiBubble({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-start gap-2">
      <BrandMark className="mt-1 h-6 w-6 shrink-0" />
      <p className="max-w-[85%] rounded-2xl rounded-tl-md bg-brand-deep px-4 py-2.5 text-[13.5px] leading-relaxed text-white">
        {children}
      </p>
    </div>
  );
}

function CandidateBubble({ children, highlight = false }: { children: ReactNode; highlight?: boolean }) {
  return (
    <div className="flex justify-end">
      <p
        className={`max-w-[85%] rounded-2xl rounded-tr-md bg-white px-4 py-2.5 text-[13.5px] leading-relaxed text-slate-700 shadow-sm ring-1 ${
          highlight ? 'ring-2 ring-brand' : 'ring-slate-100'
        }`}
      >
        {children}
      </p>
    </div>
  );
}
