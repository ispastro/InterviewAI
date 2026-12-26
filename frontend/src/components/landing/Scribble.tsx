'use client';

import { motion } from 'framer-motion';

/** A hand-drawn underline that draws itself under a word once it scrolls into view. */
export function Scribble({ className = '' }: { className?: string }) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 300 20"
      preserveAspectRatio="none"
      className={`pointer-events-none absolute -bottom-[0.22em] left-0 h-[0.32em] w-full overflow-visible ${className}`}
    >
      <motion.path
        d="M4 14 C 60 4, 120 4, 170 10 S 260 16, 296 6"
        fill="none"
        stroke="currentColor"
        strokeWidth="5"
        strokeLinecap="round"
        initial={{ pathLength: 0, opacity: 0 }}
        whileInView={{ pathLength: 1, opacity: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.5, ease: [0.22, 1, 0.36, 1] }}
      />
    </svg>
  );
}
