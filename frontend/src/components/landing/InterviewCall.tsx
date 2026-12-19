'use client';

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import Link from 'next/link';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { Captions, CaptionsOff, Mic, MicOff, Phone, PhoneOff, Target, Volume2 } from 'lucide-react';
import { focusRing } from './ui';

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
const START_SECONDS = 12 * 60 + 48;
const ROTATE_MS = 6000;

const noop = () => () => {};
const hasSpeech = () => 'speechSynthesis' in window;

function clock(total: number) {
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
}

/** A playable mock of the interview screen: the orb speaks, and mic, captions and hang-up all respond. */
export function InterviewCall() {
  const reduce = useReducedMotion();
  const [index, setIndex] = useState(0);
  const [seconds, setSeconds] = useState(START_SECONDS);
  const [muted, setMuted] = useState(false);
  const [captions, setCaptions] = useState(true);
  const [speaking, setSpeaking] = useState(false);
  const [ended, setEnded] = useState(false);
  // Browser speech is checked on the client only, so the server render matches.
  const canSpeak = useSyncExternalStore(noop, hasSpeech, () => false);
  const speakingRef = useRef(false);

  useEffect(() => {
    return () => {
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    };
  }, []);

  // Call timer.
  useEffect(() => {
    if (ended) return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [ended]);

  // Move to the next question on its own, unless the interviewer is mid-sentence.
  useEffect(() => {
    if (reduce || ended) return;
    const timer = setInterval(() => {
      if (!speakingRef.current) setIndex((i) => (i + 1) % exchanges.length);
    }, ROTATE_MS);
    return () => clearInterval(timer);
  }, [reduce, ended]);

  const stopSpeaking = useCallback(() => {
    if (canSpeak) window.speechSynthesis.cancel();
    speakingRef.current = false;
    setSpeaking(false);
  }, [canSpeak]);

  const speak = useCallback(() => {
    if (!canSpeak) return;
    if (speakingRef.current) {
      stopSpeaking();
      return;
    }
    const synth = window.speechSynthesis;
    synth.cancel();
    const utterance = new SpeechSynthesisUtterance(exchanges[index].question.replace('’', "'"));
    const voice = synth.getVoices().find((v) => v.lang.startsWith('en'));
    if (voice) utterance.voice = voice;
    utterance.rate = 1;
    utterance.onend = utterance.onerror = () => {
      speakingRef.current = false;
      setSpeaking(false);
    };
    speakingRef.current = true;
    setSpeaking(true);
    synth.speak(utterance);
  }, [canSpeak, index, stopSpeaking]);

  const hangUp = () => {
    stopSpeaking();
    setEnded(true);
  };

  const restart = () => {
    setIndex(0);
    setSeconds(START_SECONDS);
    setMuted(false);
    setCaptions(true);
    setEnded(false);
  };

  const current = exchanges[index];
  const ringsOn = speaking && !reduce;

  return (
    <div className="relative mx-auto">
      <div aria-hidden className="absolute -inset-10 rounded-[3rem] bg-[radial-gradient(closest-side,rgba(61,214,208,0.45),transparent)] blur-xl" />
      <section
        aria-label="Try the interview screen"
        className="relative w-[300px] overflow-hidden rounded-[2rem] bg-gradient-to-b from-brand-deep via-[#0A4450] to-brand-deeper p-1.5 shadow-[0_40px_80px_-30px_rgba(8,54,64,0.8)] ring-1 ring-white/10"
      >
        <div className="relative h-[492px] rounded-[1.6rem] bg-[radial-gradient(120%_70%_at_50%_0%,rgba(61,214,208,0.22),transparent)]">
          <div className="flex items-center justify-between px-4 pt-4 text-[10px] font-medium text-white/70">
            <span className="flex items-center gap-1.5 rounded-full bg-white/10 px-2 py-1">
              <span className={`h-1.5 w-1.5 rounded-full ${ended ? 'bg-white/40' : 'animate-pulse bg-rose-400'}`} />
              {ended ? 'Ended' : 'Live'} · <span className="tabular-nums">{clock(seconds)}</span>
            </span>
            <span className="tabular-nums">Q {7 + index} / 12</span>
          </div>

          <AnimatePresence mode="wait" initial={false}>
            {ended ? (
              <motion.div
                key="ended"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex h-[440px] flex-col items-center justify-center px-6 text-center"
              >
                <p className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-brand-bright">Mock finished</p>
                <p className="mt-3 text-xl font-bold tracking-tight text-white">That was the demo.</p>
                <p className="mt-2 text-[13px] text-white/70">Next time, it&rsquo;s your job post.</p>
                <Link
                  href="/register"
                  className={`mt-7 inline-flex min-h-[44px] items-center rounded-xl bg-white px-5 text-sm font-semibold text-brand-deep transition hover:bg-brand-mist ${focusRing} focus-visible:ring-offset-brand-deep`}
                >
                  Get started
                </Link>
                <button
                  type="button"
                  onClick={restart}
                  className={`mt-3 inline-flex min-h-[44px] items-center gap-2 rounded-xl px-4 text-sm font-medium text-white/80 transition hover:text-white ${focusRing} focus-visible:ring-offset-brand-deep`}
                >
                  <Phone className="h-4 w-4" aria-hidden /> Restart
                </button>
              </motion.div>
            ) : (
              <motion.div key="live" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                {/* AI interviewer: tap to hear the question */}
                <div className="flex flex-col items-center px-6 pt-8">
                  <button
                    type="button"
                    onClick={speak}
                    disabled={!canSpeak}
                    aria-pressed={speaking}
                    aria-label={speaking ? 'Stop the interviewer' : 'Hear the interviewer ask this question'}
                    className={`group relative flex h-28 w-28 cursor-pointer items-center justify-center rounded-full disabled:cursor-default ${focusRing} focus-visible:ring-offset-brand-deep`}
                  >
                    <span className={`absolute inset-0 rounded-full border border-brand-bright/50 ${ringsOn ? 'animate-pulse-ring' : 'opacity-40'}`} />
                    <span className={`absolute inset-0 rounded-full border border-brand-bright/40 [animation-delay:1.2s] ${ringsOn ? 'animate-pulse-ring' : 'opacity-0'}`} />
                    <span className="absolute inset-3 rounded-full bg-brand-bright/15 transition group-hover:bg-brand-bright/25" />
                    <span
                      className={`relative flex h-16 w-16 items-center justify-center rounded-full bg-[conic-gradient(from_200deg,#3DD6D0,#1FB5AD,#0A7B76,#3DD6D0)] shadow-[0_0_50px_rgba(61,214,208,0.55)] transition duration-300 group-hover:scale-105 ${
                        speaking && !reduce ? 'animate-pulse' : ''
                      }`}
                    >
                      <span className="absolute inset-[22%] rounded-full bg-white/25 blur-[2px]" />
                      <Volume2
                        aria-hidden
                        className={`relative h-5 w-5 text-white transition-opacity ${speaking ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100'}`}
                      />
                    </span>
                  </button>
                  <p className="mt-4 text-[10.5px] font-semibold uppercase tracking-[0.14em] text-brand-bright">
                    {speaking ? 'Interviewer speaking' : canSpeak ? 'Tap to hear the interviewer' : 'AI interviewer'}
                  </p>
                </div>

                <div className="relative h-[124px] px-5 pt-3" aria-live="polite">
                  <AnimatePresence mode="wait">
                    <motion.div
                      key={`${index}-${captions}`}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -6, transition: { duration: 0.18 } }}
                      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                      className="text-center"
                    >
                      <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 text-[9.5px] font-medium text-white/75">
                        <Target className="h-2.5 w-2.5" aria-hidden /> {current.tag}
                      </span>
                      {captions ? (
                        <p className="mt-2.5 text-[13px] leading-relaxed text-white">&ldquo;{current.question}&rdquo;</p>
                      ) : (
                        <p className="mt-6 text-[12px] italic text-white/50">Captions off</p>
                      )}
                    </motion.div>
                  </AnimatePresence>
                </div>

                <div className="mx-3 rounded-2xl bg-white/[0.07] p-3 ring-1 ring-white/10">
                  <div className="flex items-center justify-between text-[10px] font-medium text-white/60">
                    <span>{muted ? 'You · muted' : 'You · speaking'}</span>
                    {muted ? <MicOff className="h-3 w-3" aria-hidden /> : <Mic className="h-3 w-3" aria-hidden />}
                  </div>
                  <div aria-hidden className="mt-2 flex h-7 items-center gap-[3px]">
                    {bars.map((h, i) => (
                      <span
                        key={i}
                        className={`w-1 origin-center rounded-full transition-[height,background-color] duration-300 ${
                          muted ? 'bg-white/20' : 'animate-wave bg-gradient-to-t from-brand to-brand-bright motion-reduce:animate-none'
                        }`}
                        style={{ height: muted ? '3px' : `${h}px`, animationDelay: `${(i % 7) * 120}ms` }}
                      />
                    ))}
                  </div>
                </div>

                <div className="flex items-center justify-center gap-3 py-4">
                  <button
                    type="button"
                    onClick={() => setCaptions((c) => !c)}
                    aria-pressed={captions}
                    aria-label={captions ? 'Turn captions off' : 'Turn captions on'}
                    className={`flex h-11 w-11 items-center justify-center rounded-full ring-1 transition active:scale-95 ${focusRing} focus-visible:ring-offset-brand-deep ${
                      captions ? 'bg-white/10 ring-white/15 hover:bg-white/20' : 'bg-white/5 ring-white/10 hover:bg-white/15'
                    }`}
                  >
                    {captions ? <Captions className="h-4 w-4 text-white/80" /> : <CaptionsOff className="h-4 w-4 text-white/50" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => setMuted((m) => !m)}
                    aria-pressed={muted}
                    aria-label={muted ? 'Unmute microphone' : 'Mute microphone'}
                    className={`flex h-12 w-12 items-center justify-center rounded-full shadow-lg transition active:scale-95 ${focusRing} focus-visible:ring-offset-brand-deep ${
                      muted ? 'bg-white/15 ring-1 ring-white/25 hover:bg-white/25' : 'bg-white hover:bg-brand-mist'
                    }`}
                  >
                    {muted ? <MicOff className="h-5 w-5 text-white" /> : <Mic className="h-5 w-5 text-brand-deep" />}
                  </button>
                  <button
                    type="button"
                    onClick={hangUp}
                    aria-label="End the interview"
                    className={`flex h-11 w-11 items-center justify-center rounded-full bg-rose-500/90 transition hover:bg-rose-500 active:scale-95 ${focusRing} focus-visible:ring-offset-brand-deep`}
                  >
                    <PhoneOff className="h-4 w-4 text-white" />
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </section>
    </div>
  );
}
