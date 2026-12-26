'use client';

import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { ArrowRight, AudioLines, Lightbulb, RotateCcw, Square, Volume2 } from 'lucide-react';
import { focusRing } from './ui';

const opening = 'A launch doubles your traffic. Orders start piling up in the queue. What do you do first?';

const paths = [
  {
    answer: 'Add more workers.',
    question: 'More workers drain the queue faster, but database latency spikes. What would you change?',
    choices: [
      {
        answer: 'Limit concurrent writes.',
        feedback: 'You protected the database by limiting writes. Explain how you’d tune that limit using queue age and database latency.',
      },
      {
        answer: 'Increase the connection pool.',
        feedback: 'A larger pool can help if workers are waiting for connections. Check database capacity first. More connections could overload it.',
      },
    ],
  },
  {
    answer: 'Trace the slowest step.',
    question: 'Your trace shows that each order makes 30 database calls. How would you cut that down?',
    choices: [
      {
        answer: 'Batch the reads into one query.',
        feedback: 'You targeted the repeated calls directly. Strengthen your answer by comparing query count and order processing time before and after batching.',
      },
      {
        answer: 'Cache repeated lookups.',
        feedback: 'Caching can reduce repeated reads. Name a safe value to cache, like a product description, and explain how you’d keep inventory counts fresh.',
      },
    ],
  },
];

const subscribe = () => () => {};
const hasSpeech = () => Boolean(window.speechSynthesis && window.SpeechSynthesisUtterance);
const focus = `${focusRing} focus-visible:ring-offset-brand-deeper`;

export function InterviewCall() {
  const [path, setPath] = useState<(typeof paths)[number] | null>(null);
  const [result, setResult] = useState<(typeof paths)[number]['choices'][number] | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [audioFailed, setAudioFailed] = useState(false);
  const canSpeak = useSyncExternalStore(subscribe, hasSpeech, () => false);
  const speech = useRef<SpeechSynthesisUtterance | null>(null);
  const firstChoice = useRef<HTMLButtonElement>(null);
  const question = path?.question ?? opening;
  const step = result ? 3 : path ? 2 : 1;

  useEffect(() => {
    if (step > 1) firstChoice.current?.focus({ preventScroll: true });
  }, [step]);

  useEffect(() => () => {
    if (speech.current) {
      speech.current = null;
      window.speechSynthesis.cancel();
    }
  }, []);

  function stop() {
    if (!speech.current) return;
    speech.current = null;
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }

  function listen() {
    if (speech.current) return stop();
    const utterance = new SpeechSynthesisUtterance(question);
    utterance.lang = 'en-US';
    utterance.onend = utterance.onerror = (event: Event) => {
      if (speech.current !== utterance) return;
      speech.current = null;
      setSpeaking(false);
      setAudioFailed(event.type === 'error');
    };
    speech.current = utterance;
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  }

  function choose(index: number) {
    stop();
    if (path) setResult(path.choices[index]);
    else setPath(paths[index]);
  }

  return (
    <section
      aria-label="Backend interview demo"
      className="relative w-[min(360px,calc(100vw-2.5rem))] rounded-[2rem] bg-gradient-to-br from-[#2c7479] via-brand-deep to-[#062f39] p-1.5 text-white shadow-[0_32px_64px_-24px_rgba(8,54,64,0.55)]"
    >
      <div className="flex min-h-[510px] flex-col rounded-[1.65rem] bg-[radial-gradient(ellipse_at_50%_22%,#12545c,#082f39_66%)] px-4 pb-5 pt-4 sm:px-5">
        <div className="flex items-center justify-between text-xs font-semibold">
          <span className="flex items-center gap-2">
            <span className="size-2 rounded-full bg-brand-bright" />
            Backend interview
          </span>
          <span className="rounded-full bg-white/10 px-3 py-1 text-teal-100">Demo</span>
        </div>
        <div aria-hidden className="mt-4 flex gap-1.5">
          {[1, 2, 3].map((n) => (
            <span key={n} className={`h-1 flex-1 rounded-full transition-colors ${n <= step ? 'bg-brand-bright' : 'bg-white/15'}`} />
          ))}
        </div>

        <div aria-hidden className="relative mx-auto mb-5 mt-7 grid size-20 place-items-center rounded-full bg-teal-300/10 ring-1 ring-teal-200/25">
          {speaking && <span className="absolute inset-0 rounded-full border border-brand-bright motion-safe:animate-pulse-ring" />}
          <span className="grid size-16 place-items-center rounded-full bg-[radial-gradient(circle_at_32%_20%,#cbfff5,#41e1d3_42%,#0f938b_92%)] text-brand-deeper shadow-[0_0_32px_#35dacf55]">
            {result ? <Lightbulb size={28} /> : <AudioLines size={30} />}
          </span>
        </div>

        <div aria-live="polite" aria-atomic="true" className="text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-200">
            {result ? 'Sample feedback' : path ? 'Follow-up' : 'System design'}
          </p>
          <p className="mt-3 text-[17px] font-medium leading-snug tracking-[-0.015em] [text-wrap:pretty]">
            {result?.feedback ?? question}
          </p>
        </div>

        {!result && canSpeak && (
          <button type="button" onClick={listen} className={`mx-auto flex min-h-11 items-center gap-2 rounded-lg px-3 text-xs font-semibold text-teal-100 hover:text-white ${focus}`}>
            {speaking ? <Square size={13} aria-hidden /> : <Volume2 size={16} aria-hidden />}
            {speaking ? 'Stop audio' : audioFailed ? 'Audio unavailable · Retry' : 'Hear question'}
          </button>
        )}

        <div className="mt-auto pt-3">
          {result ? (
            <p className="mb-4 rounded-xl bg-white/[0.07] p-3 text-sm">
              <span className="mb-1 block text-xs text-teal-100">Your answer</span>
              {result.answer}
            </p>
          ) : (
            <p className="mb-2 text-xs font-medium text-white/75">Choose a sample answer</p>
          )}
          <div className="grid gap-2">
            {(result ? ['Try again'] : (path?.choices ?? paths).map((option) => option.answer)).map((label, index) => (
              <button
                ref={index === 0 ? firstChoice : undefined}
                key={index}
                type="button"
                onClick={() => {
                  if (result) {
                    setPath(null);
                    setResult(null);
                  } else {
                    choose(index);
                  }
                }}
                className={`group/choice flex min-h-12 items-center justify-between gap-2 rounded-xl border px-3 text-left text-sm font-semibold transition-colors ${focus} ${
                  result ? 'border-transparent bg-teal-100 text-brand-deeper hover:bg-white' : 'border-white/15 bg-white/[0.07] hover:border-teal-200/60 hover:bg-teal-200/10'
                }`}
              >
                {label}
                {result ? <RotateCcw size={16} aria-hidden /> : <ArrowRight size={16} aria-hidden className="shrink-0 text-brand-bright motion-safe:transition-transform motion-safe:group-hover/choice:translate-x-0.5" />}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
