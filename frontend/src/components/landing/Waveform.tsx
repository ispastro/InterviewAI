export function Waveform({ immersive = false }: { immersive?: boolean }) {
  return (
    <svg aria-hidden viewBox="0 0 1100 360" preserveAspectRatio="none" className={`pointer-events-none absolute inset-0 -z-10 size-full text-brand-bright/25 ${immersive ? 'hero-waves' : ''}`}>
      {Array.from({ length: 22 }, (_, i) => (
        <path
          key={i}
          d={`M-20 ${60 + i * 12} C200 ${40 + i * 8} 180 390 520 ${400 + i * 6} S910 ${i * 15} 1120 ${290 - i * 11}`}
          vectorEffect={immersive ? 'non-scaling-stroke' : undefined} fill="none" stroke="currentColor"
        />
      ))}
    </svg>
  );
}
