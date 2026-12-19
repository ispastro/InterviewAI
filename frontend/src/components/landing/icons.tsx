import { useId } from 'react';

/**
 * InterviewMe mark: a person (the dot of the "i") whose body ribbons into an "M".
 * Drawn on one continuous teal gradient so it reads on light and dark backgrounds.
 */
export function BrandMark({ className = 'h-8 w-8' }: { className?: string }) {
  const id = useId();
  const fill = `url(#${id}-g)`;
  return (
    <svg viewBox="335 40 900 900" className={className} aria-hidden focusable="false">
      <defs>
        <linearGradient id={`${id}-g`} gradientUnits="userSpaceOnUse" x1="380" y1="790" x2="1200" y2="250">
          <stop offset="0" stopColor="#0B4B55" />
          <stop offset="0.55" stopColor="#14A69E" />
          <stop offset="1" stopColor="#3FE0D2" />
        </linearGradient>
      </defs>
      <circle cx="573" cy="297" r="97" fill={fill} />
      <polygon points="960,610 960,555 1155,360 1155,610" fill={fill} />
      <rect x="965" y="540" width="240" height="240" rx="48" fill={fill} />
      <path
        d="M425 775V540C425 470 500 455 545 500L690 645C720 675 765 675 795 645L1085 355C1115 325 1145 330 1145 400V700"
        fill="none"
        stroke={fill}
        strokeWidth="120"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** Official GitHub mark (Primer Octicons "mark-github", MIT licence). */
export function GitHubMark({ className = 'h-4 w-4' }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={className} fill="currentColor" aria-hidden focusable="false">
      <path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z" />
    </svg>
  );
}
