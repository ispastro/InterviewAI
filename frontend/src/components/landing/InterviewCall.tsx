'use client';

import { useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { Captions, MessagesSquare, Mic, PhoneOff, Target } from 'lucide-react';

const exchanges = [
  {
    tag: 'Requirement · Distributed systems',
    question: 'You mentioned the queue backed up during the launch. What did you change so it couldn’t happen again?',
  },
  {
    tag: 'Culture value · Ownership',
    question: 'Who did you bring in while you were fixing it, and how did you keep them updated?',
  },
  {
    tag: 'Follow-up · Depth check',
    question: 'Why back-pressure rather than just adding more consumers? Walk me through the trade-off.',
  },
];

const bars = [10, 18, 26, 14, 22, 30, 12, 20, 26, 11, 18, 28, 14, 22, 9, 16, 24, 12, 20, 15];

export function InterviewCall() {
  const reduce = useReducedMotion();
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (reduce) return;
    const timer = setInterval(() => setIndex((i) => (i + 1) % exchanges.length), 5200);
    return () => clearInterval(timer);
  }, [reduce]);

  const current = exchanges[index];

  return (
    <div className="relative mx-auto grid max-w-5xl items-center gap-6 md:grid-cols-[1fr_auto_1fr] md:gap-0">
      <FeatureNote
        icon={MessagesSquare}
        title="Adapts to every answer"
        text="Follow-ups build on what the candidate actually said, not a fixed script."
        side="left"
      />

      <div className="relative mx-auto" role="img" aria-label="A live AI interview asking a candidate follow-up questions.">
        <div aria-hidden className="absolute -inset-10 rounded-[3rem] bg-[radial-gradient(closest-side,rgba(61,214,208,0.45),transparent)] blur-xl" />
        <div
          aria-hidden
          className="relative w-[300px] overflow-hidden rounded-[2rem] bg-gradient-to-b from-brand-deep via-[#0A4450] to-brand-deeper p-1.5 shadow-[0_40px_80px_-30px_rgba(8,54,64,0.8)] ring-1 ring-white/10"
        >
          <div className="rounded-[1.6rem] bg-[radial-gradient(120%_70%_at_50%_0%,rgba(61,214,208,0.22),transparent)]">
            <div className="flex items-center justify-between px-4 pt-4 text-[10px] font-medium text-white/70">
              <span className="flex items-center gap-1.5 rounded-full bg-white/10 px-2 py-1">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-rose-400" /> Live · 12:48
              </span>
              <span className="tabular-nums">Q 7 / 12</span>
            </div>

            {/* AI interviewer */}
            <div className="flex flex-col items-center px-6 pt-8">
              <div className="relative flex h-28 w-28 items-center justify-center">
                <span className="absolute inset-0 animate-pulse-ring rounded-full border border-brand-bright/50 motion-reduce:animate-none" />
                <span className="absolute inset-0 animate-pulse-ring rounded-full border border-brand-bright/40 [animation-delay:1.2s] motion-reduce:animate-none" />
                <span className="absolute inset-3 rounded-full bg-brand-bright/15" />
                <span className="relative h-16 w-16 rounded-full bg-[conic-gradient(from_200deg,#3DD6D0,#1FB5AD,#0A7B76,#3DD6D0)] shadow-[0_0_50px_rgba(61,214,208,0.55)]">
                  <span className="absolute inset-[22%] rounded-full bg-white/25 blur-[2px]" />
                </span>
              </div>
              <p className="mt-4 text-[10.5px] font-semibold uppercase tracking-[0.14em] text-brand-bright">AI interviewer</p>
            </div>

            <div className="relative h-[124px] px-5 pt-3">
              <AnimatePresence mode="wait">
                <motion.div
                  key={index}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6, transition: { duration: 0.18 } }}
                  transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                  className="text-center"
                >
                  <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 text-[9.5px] font-medium text-white/75">
                    <Target className="h-2.5 w-2.5" /> {current.tag}
                  </span>
                  <p className="mt-2.5 text-[13px] leading-relaxed text-white">&ldquo;{current.question}&rdquo;</p>
                </motion.div>
              </AnimatePresence>
            </div>

            <div className="mx-3 rounded-2xl bg-white/[0.07] p-3 ring-1 ring-white/10">
              <div className="flex items-center justify-between text-[10px] font-medium text-white/60">
                <span>Candidate · speaking</span>
                <Captions className="h-3 w-3" />
              </div>
              <div className="mt-2 flex h-7 items-center gap-[3px]">
                {bars.map((h, i) => (
                  <span
                    key={i}
                    className="w-1 origin-center animate-wave rounded-full bg-gradient-to-t from-brand to-brand-bright motion-reduce:animate-none"
                    style={{ height: `${h}px`, animationDelay: `${(i % 7) * 120}ms` }}
                  />
                ))}
              </div>
            </div>

            <div className="flex items-center justify-center gap-3 py-4">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/15">
                <Captions className="h-4 w-4 text-white/80" />
              </span>
              <span className="flex h-12 w-12 items-center justify-center rounded-full bg-white shadow-lg">
                <Mic className="h-5 w-5 text-brand-deep" />
              </span>
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-rose-500/90">
                <PhoneOff className="h-4 w-4 text-white" />
              </span>
            </div>
          </div>
        </div>
      </div>

      <FeatureNote
        icon={Target}
        title="Built from your job"
        text="Every question maps to a requirement or culture value you defined."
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
  icon: typeof MessagesSquare;
  title: string;
  text: string;
  side: 'left' | 'right';
}) {
  return (
    <div className={`flex items-center ${side === 'left' ? 'md:flex-row' : 'md:flex-row-reverse'}`}>
      <div className="flex-1 rounded-2xl bg-white p-5 shadow-[0_18px_40px_-24px_rgba(11,26,30,0.35)] ring-1 ring-brand-line md:max-w-[250px]">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-mist">
          <Icon className="h-4 w-4 text-brand-text" aria-hidden />
        </span>
        <h3 className="mt-3.5 text-[15px] font-semibold text-brand-ink">{title}</h3>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{text}</p>
      </div>
      <span aria-hidden className="hidden h-px w-14 bg-[repeating-linear-gradient(90deg,#9FDCD8_0_6px,transparent_6px_12px)] md:block lg:w-20" />
    </div>
  );
}
