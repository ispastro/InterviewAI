/** Outline version of the InterviewMe mark and wordmark for the dark footer. */
export function FooterWordmark() {
  return (
    <svg
      aria-hidden
      focusable="false"
      viewBox="0 0 1200 164"
      className="block w-full"
      fill="url(#footer-ink)"
      stroke="url(#footer-edge)"
      strokeWidth="clamp(1px, 0.12vw, 1.6px)"
    >
      <defs>
        <linearGradient id="footer-edge" x1="0" y1="0" x2="1" y2="0">
          <stop className="text-brand-bright" stopColor="currentColor" />
          <stop offset=".5" className="text-teal-200" stopColor="currentColor" />
          <stop offset="1" className="text-brand" stopColor="currentColor" />
        </linearGradient>
        <linearGradient id="footer-ink" x2="0" y2="1">
          <stop className="text-brand-deep" stopColor="currentColor" />
          <stop offset="1" className="text-brand-deeper" stopColor="currentColor" />
        </linearGradient>
      </defs>
      <g strokeLinejoin="round">
        <circle cx="45" cy="29" r="17" vectorEffect="non-scaling-stroke" />
        <path
          d="M5 132V80C5 59 27 50 42 65L75 98Q80 103 85 98L139 44C151 32 171 39 171 57V123Q171 132 162 132H134Q125 132 125 123V89L97 117Q80 134 63 117L29 83V132Z"
          vectorEffect="non-scaling-stroke"
        />
      </g>
      <text
        x="207"
        y="132"
        textLength="986"
        lengthAdjust="spacingAndGlyphs"
        fontSize="159"
        fontWeight="800"
        letterSpacing="-6"
        paintOrder="stroke fill"
        strokeWidth="clamp(1.6px, 0.2vw, 3px)"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      >
        InterviewMe
      </text>
    </svg>
  );
}
