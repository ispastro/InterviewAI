import { Plus } from 'lucide-react';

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
    a: 'Every company’s data is isolated at the database level with row-level security, and every action inside your organization is written to an append-only audit log.',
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

/** Native details/summary: keyboard and screen-reader accessible with no JavaScript. */
export function Faq() {
  return (
    <div className="divide-y divide-brand-line rounded-3xl bg-white ring-1 ring-brand-line">
      {faqs.map(({ q, a }) => (
        <details key={q} className="group px-6 [&_summary::-webkit-details-marker]:hidden">
          <summary className="flex min-h-[64px] cursor-pointer list-none items-center justify-between gap-6 py-5 text-left text-base font-semibold text-brand-ink outline-none transition-colors hover:text-brand-deep focus-visible:text-brand-text">
            {q}
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-mist text-brand-text transition-transform duration-300 group-open:rotate-45">
              <Plus className="h-4 w-4" aria-hidden />
            </span>
          </summary>
          <p className="-mt-1 pb-6 pr-12 text-[15px] leading-relaxed text-slate-600">{a}</p>
        </details>
      ))}
    </div>
  );
}
