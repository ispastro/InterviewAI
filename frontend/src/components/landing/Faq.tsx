import { focusRing } from './ui';

const faqs = [
  {
    q: 'Do candidates know they are talking to an AI?',
    a: 'Always. The interview introduces itself as an AI interviewer before it starts, and candidates can see how their answers will be used.',
  },
  {
    q: 'Does the AI make the hiring decision?',
    a: 'No. It recommends, with the evidence behind every score. People make the decision, and any interview the AI is unsure about goes to your review queue.',
  },
  {
    q: 'Do you analyse faces, voice tone or emotions?',
    a: 'No. We evaluate what candidates say against a rubric. We never infer emotions or personality from faces or voices.',
  },
  {
    q: 'How is our data kept separate from other companies?',
    a: 'Every company’s data is isolated at the database level with row-level security, and changes to roles, candidates and team members are recorded in an audit log your admins can review.',
  },
  {
    q: 'Can we adjust the questions and rubric?',
    a: 'Yes. The plan is generated from your job requirements and culture values, and your team can review and edit it before inviting anyone.',
  },
  {
    q: 'Is InterviewMe open source?',
    a: 'Yes. The code is public on GitHub, so you can see exactly how interviews are run and scored.',
  },
];

/**
 * Native details/summary, so it works without JavaScript and with any screen
 * reader. Sharing a name makes it exclusive (one answer open at a time), and
 * ::details-content animates the height where the browser supports it.
 */
export function Faq() {
  return (
    <div className="space-y-2">
      {faqs.map(({ q, a }, i) => (
        <details
          key={q}
          name="faq"
          open={i === 0}
          className="faq group rounded-2xl ring-1 ring-transparent transition-[background-color,box-shadow] duration-300 open:bg-white open:shadow-[0_24px_50px_-30px_rgba(8,54,64,0.35)] open:ring-brand-line [&_summary::-webkit-details-marker]:hidden"
        >
          <summary
            className={`flex min-h-[68px] cursor-pointer list-none items-center gap-5 rounded-2xl px-5 py-5 text-left outline-none transition-colors hover:bg-white/70 group-open:hover:bg-transparent sm:px-6 ${focusRing}`}
          >
            <span className="w-6 shrink-0 font-mono text-xs font-medium tabular-nums text-slate-400 transition-colors group-open:text-brand-text">
              {String(i + 1).padStart(2, '0')}
            </span>
            <span className="flex-1 text-base font-semibold tracking-[-0.01em] text-slate-600 transition-colors group-open:text-brand-ink group-hover:text-brand-ink sm:text-[17px]">
              {q}
            </span>
            {/* Plus that folds into a minus */}
            <span
              aria-hidden
              className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full ring-1 ring-brand-line transition-colors duration-300 group-open:bg-brand-deep group-open:ring-brand-deep"
            >
              <span className="absolute h-[1.5px] w-3.5 rounded-full bg-brand-deep transition-colors duration-300 group-open:bg-white" />
              <span className="absolute h-3.5 w-[1.5px] rounded-full bg-brand-deep transition-transform duration-300 group-open:rotate-90 group-open:scale-y-0" />
            </span>
          </summary>
          <p className="pb-6 pl-16 pr-6 text-[15px] leading-relaxed text-slate-600 sm:pl-[4.25rem] sm:pr-16">{a}</p>
        </details>
      ))}
    </div>
  );
}
