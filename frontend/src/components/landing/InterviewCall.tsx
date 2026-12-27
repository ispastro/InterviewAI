'use client';

import { useEffect, useRef, useState } from 'react';
import { MicOff, Pause, PhoneOff, Play, RotateCcw, Volume2, VolumeX } from 'lucide-react';
import { focusRing } from './ui';
import styles from './InterviewCall.module.css';
import { cues, duration } from './interview-demo.json';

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
  const [position, setPosition] = useState(0);
  const [muted, setMuted] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const player = useRef<HTMLButtonElement>(null);
  const audio = useRef<HTMLAudioElement>(null);
  const ended = state === 'ended' || (unavailable && position >= duration);
  const playing = state === 'playing' && !ended;
  const seconds = Math.floor(position);
  const cue = cues.reduce((current, next) => next.start <= position ? next : current);

  // Keep the transcript playable if the browser cannot load or decode the MP3.
  useEffect(() => {
    if (!playing || !unavailable) return;
    const timer = window.setInterval(() => {
      setPosition(time => Math.min(duration, time + 0.1));
    }, 100);
    return () => window.clearInterval(timer);
  }, [playing, unavailable]);

  useEffect(() => {
    const track = audio.current;
    return () => track?.pause();
  }, []);

  function toggle() {
    const track = audio.current;
    if (playing) {
      track?.pause();
      setState('paused');
      return;
    }
    if (ended) {
      setPosition(0);
      if (track) track.currentTime = 0;
    }
    setState('playing');
    if (track && !unavailable) {
      track.play().catch(error => {
        if (error.name !== 'AbortError') setUnavailable(true);
      });
    }
  }

  const label = ended ? 'Replay demo' : playing ? 'Pause demo' : state === 'paused' ? 'Resume demo' : 'Play demo';

  return (
    <section aria-label="Sample interview call" className="w-[min(360px,calc(100vw-2.5rem))] rounded-[2rem] bg-gradient-to-br from-[#32747a] via-[#103d46] to-[#062831] p-1.5 text-white shadow-[0_30px_64px_-24px_rgba(8,54,64,0.6)]">
      <audio
        ref={audio}
        preload="none"
        src="/interview-demo.mp3"
        muted={muted}
        onTimeUpdate={event => setPosition(event.currentTarget.currentTime)}
        onEnded={() => setState('ended')}
        onError={() => setUnavailable(true)}
      />
      <div className="flex min-h-[520px] flex-col items-center rounded-[1.65rem] bg-[radial-gradient(ellipse_at_50%_28%,#0d5059,#06222d_65%)] px-5 pb-5 pt-4">
        <div className="flex w-full items-center justify-between text-xs font-semibold text-teal-50">
          <span className="flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5">
            <span className={`size-1.5 rounded-full ${playing ? 'bg-rose-400' : 'bg-teal-300'}`} />
            {ended ? 'Ended' : playing ? 'Playing' : state === 'paused' ? 'Paused' : 'Voice demo'}
          </span>
          <span className="font-mono text-white/75">{String(Math.floor(seconds / 60)).padStart(2, '0')}:{String(seconds % 60).padStart(2, '0')}</span>
        </div>
        <VoiceOrb active={playing && cue.speaker === 'Interviewer'} />
        <div aria-live="polite" className="text-center">
          <p className="text-xs font-semibold tracking-wide text-teal-200">
            {ended ? 'Demo ended' : cue.speaker}
          </p>
          <p className="mt-2 min-h-[6.875rem] text-base font-medium leading-snug [text-wrap:balance]">
            {ended ? 'Replay the conversation or practise with your own job post.' : `“${cue.text}”`}
          </p>
        </div>
        <div aria-hidden className="mt-auto flex h-10 items-center gap-[3px]">
          {Array.from({ length: 37 }, (_, i) => (
            <span key={i} className={`w-[3px] rounded-full bg-teal-300 transition-[height] ${playing ? 'motion-safe:animate-wave' : ''}`}
              style={{ height: ended ? 3 : 4 + Math.sin(i * Math.PI / 36) * (14 + 12 * Math.cos(i * 2)), animationDelay: `-${i * 137}ms` }} />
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
            onClick={() => { audio.current?.pause(); setState('ended'); player.current?.focus(); }}>
            <PhoneOff size={19} />
          </button>
        </div>
        <p className="flex items-center gap-1.5 text-[11px] text-white/70">
          <MicOff size={13} aria-hidden /> {unavailable ? 'Captions only · Audio unavailable' : 'AI voices · Microphone off'}
        </p>
      </div>
    </section>
  );
}
