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
          <stop stopColor="#25676e" />
          <stop offset=".32" stopColor="#35888d" />
          <stop offset=".52" stopColor="#87e9dc" />
          <stop offset=".74" stopColor="#327a81" />
          <stop offset="1" stopColor="#21565f" />
        </linearGradient>
        <linearGradient id="footer-ink" x2="0" y2="1">
          <stop stopColor="#12313a" stopOpacity=".48" />
          <stop offset="1" stopColor="#07171f" stopOpacity=".08" />
        </linearGradient>
      </defs>
      <g stroke="#409e9d" strokeLinejoin="round">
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
        fill="#071b23"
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
