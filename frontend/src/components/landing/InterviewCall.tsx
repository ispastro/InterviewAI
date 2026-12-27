'use client';

import { useEffect, useRef, useState } from 'react';
import { MicOff, Pause, PhoneOff, Play, RotateCcw, Volume2, VolumeX } from 'lucide-react';
import { focusRing } from './ui';
import styles from './InterviewCall.module.css';

const lines = [
  'Tell me about a time your system struggled under heavy traffic.',
  'During a launch, orders started backing up. We traced it to a slow database query.',
  'How did you know the query was the bottleneck?',
  'Our traces showed it took up most of each request. Adding an index cut response time in half.',
  'What did you put in place to catch that earlier next time?',
  'We added a load test before releases and an alert for the age of the oldest order.',
  'Thanks. That gives me a clear picture of how you handled the incident.',
];

type Playback = 'ready' | 'playing' | 'paused' | 'ended';
const control = `grid size-12 place-items-center rounded-full transition-colors ${focusRing} focus-visible:ring-offset-brand-deeper`;

function VoiceOrb({ active }: { active: boolean }) {
  return (
    <div aria-hidden className={styles.orb} data-active={active}>
      <svg viewBox="0 0 160 160" className={styles.ribbons}>
        {Array.from({ length: 30 }, (_, i) => (
          <path key={i} d={`M-10 ${46 + i * 2} C48 ${-30 + i * 6},96 ${192 - i * 5},170 ${54 + i * 2}`}
            fill="none" stroke="white" strokeWidth=".8" opacity={0.24 + i / 60} />
        ))}
      </svg>
    </div>
  );
}

export function InterviewCall() {
  const [state, setState] = useState<Playback>('ready');
  const [index, setIndex] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [muted, setMuted] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const [thinking, setThinking] = useState(false);
  const player = useRef<HTMLButtonElement>(null);
  const playing = state === 'playing';
  const ended = state === 'ended';
  const candidate = index % 2 === 1;

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => setSeconds(s => s + 1), 1000);
    return () => window.clearInterval(timer);
  }, [playing]);

  // Follow speech completion when available. Muted and text-only playback use reading time.
  useEffect(() => {
    if (!playing) return;
    if (thinking) {
      const timer = window.setTimeout(() => {
        setIndex(i => i + 1);
        setThinking(false);
      }, 1200);
      return () => window.clearTimeout(timer);
    }

    const line = lines[index];
    const duration = Math.max(4200, line.split(' ').length * 400);
    let utterance: SpeechSynthesisUtterance | undefined;
    let timer: number;
    let finished = false;
    function advance() {
      if (finished) return;
      finished = true;
      window.clearTimeout(timer);
      if (index === lines.length - 1) setState('ended');
      else if (candidate) setThinking(true);
      else setIndex(i => i + 1);
    }

    timer = window.setTimeout(advance, duration);
    if (!muted && !unavailable) {
      if (window.speechSynthesis && window.SpeechSynthesisUtterance) {
        const synth = window.speechSynthesis;
        utterance = new SpeechSynthesisUtterance(line);
        const voices = synth.getVoices().filter(v => v.lang.startsWith('en'));
        utterance.lang = 'en-US';
        utterance.voice = voices[candidate ? 1 : 0] ?? voices[0] ?? null;
        utterance.pitch = candidate ? 0.92 : 1.05;
        utterance.onend = advance;
        utterance.onerror = () => {
          if (!finished) setUnavailable(true);
        };
        window.clearTimeout(timer);
        timer = window.setTimeout(advance, duration + 4000);
        synth.speak(utterance);
      } else {
        window.clearTimeout(timer);
        timer = window.setTimeout(() => setUnavailable(true), 0);
      }
    }
    return () => {
      finished = true;
      window.clearTimeout(timer);
      if (utterance) {
        utterance.onend = utterance.onerror = null;
        if (window.speechSynthesis.speaking || window.speechSynthesis.pending) window.speechSynthesis.cancel();
      }
    };
  }, [playing, index, thinking, muted, unavailable, candidate]);

  function toggle() {
    if (ended) {
      setIndex(0);
      setSeconds(0);
      setThinking(false);
    }
    setState(playing ? 'paused' : 'playing');
  }

  const label = ended ? 'Replay demo' : playing ? 'Pause demo' : state === 'paused' ? 'Resume demo' : 'Play demo';
  const speaker = thinking ? 'Thinking…' : candidate ? 'Candidate' : 'AI interviewer';

  return (
    <section aria-label="Sample interview call" className="w-[min(360px,calc(100vw-2.5rem))] rounded-[2rem] bg-gradient-to-br from-[#32747a] via-[#103d46] to-[#062831] p-1.5 text-white shadow-[0_30px_64px_-24px_rgba(8,54,64,0.6)]">
      <div className="flex min-h-[520px] flex-col items-center rounded-[1.65rem] bg-[radial-gradient(ellipse_at_50%_28%,#0d5059,#06222d_65%)] px-5 pb-5 pt-4">
        <div className="flex w-full items-center justify-between text-xs font-semibold text-teal-50">
          <span className="flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5">
            <span className={`size-1.5 rounded-full ${playing ? 'bg-rose-400' : 'bg-teal-300'}`} />
            {ended ? 'Ended' : playing ? 'Playing' : state === 'paused' ? 'Paused' : 'Voice demo'}
          </span>
          <span className="font-mono text-white/75">{String(Math.floor(seconds / 60)).padStart(2, '0')}:{String(seconds % 60).padStart(2, '0')}</span>
        </div>
        <VoiceOrb active={playing && !candidate && !thinking} />
        <div aria-live="polite" className="text-center">
          <p className="text-xs font-semibold tracking-wide text-teal-200">
            {ended ? 'Demo ended' : playing && candidate && !thinking ? 'Listening · Candidate' : speaker}
          </p>
          <p className="mt-2 min-h-[5.5rem] text-base font-medium leading-snug [text-wrap:balance]">
            {ended ? 'Replay the conversation or practise with your own job post.' : thinking ? '…' : `“${lines[index]}”`}
          </p>
        </div>
        <div aria-hidden className="mt-auto flex h-10 items-center gap-[3px]">
          {Array.from({ length: 37 }, (_, i) => (
            <span key={i} className={`w-[3px] rounded-full bg-teal-300 transition-[height] ${playing && !thinking ? 'motion-safe:animate-wave' : ''}`}
              style={{ height: ended || thinking ? 3 : 4 + Math.sin(i * Math.PI / 36) * (14 + 12 * Math.cos(i * 2)), animationDelay: `-${i * 137}ms` }} />
          ))}
        </div>
        <div className="my-4 flex items-center gap-5">
          <button type="button" disabled={unavailable} aria-label={unavailable ? 'Audio unavailable' : muted ? 'Unmute audio' : 'Mute audio'}
            className={`${control} bg-white/10 hover:bg-white/20 disabled:opacity-50`} onClick={() => setMuted(!muted)}>
            {muted || unavailable ? <VolumeX size={20} /> : <Volume2 size={20} />}
          </button>
          <button type="button" ref={player} aria-label={label} onClick={toggle}
            className={`flex h-12 items-center gap-2 rounded-full bg-white px-4 text-sm font-bold text-brand-deeper hover:bg-teal-50 ${focusRing}`}>
            {ended ? <RotateCcw size={17} /> : playing ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
            {label.split(' ')[0]}
          </button>
          <button type="button" aria-label="End demo" disabled={ended} className={`${control} bg-rose-500 hover:bg-rose-600 disabled:opacity-40`}
            onClick={() => { setState('ended'); player.current?.focus(); }}>
            <PhoneOff size={19} />
          </button>
        </div>
        <p className="flex items-center gap-1.5 text-[11px] text-white/70">
          <MicOff size={13} aria-hidden /> {unavailable ? 'Captions only · Audio unavailable' : 'Sample call · Microphone off'}
        </p>
      </div>
    </section>
  );
}
