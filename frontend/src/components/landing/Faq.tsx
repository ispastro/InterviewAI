import { focusRing } from './ui';

const faqs = [
  {
    q: 'What does it cost?',
    a: 'InterviewMe is free to use. Your AI provider may charge for generating plans, running interviews and writing feedback. The sample call on this page uses no API credits.',
  },
  {
    q: 'Which AI providers can I use?',
    a: 'Connect OpenAI, Anthropic, Groq, Google Gemini or OpenRouter. You can also configure a compatible OpenAI API endpoint.',
  },
  {
    q: 'How is my API key stored?',
    a: 'InterviewMe encrypts your key before saving it. You can check or delete it from the Keys page without displaying the full key.',
  },
  {
    q: 'Do I need a CV?',
    a: 'No. Start with the job post. A CV helps tailor questions to your experience, but the skills you practise come from the role.',
  },
  {
    q: 'How are my answers scored?',
    a: 'The AI rates each skill from 1 to 4 using the scoring guide in your plan. Each rating needs a quote from your answers. Skills without enough evidence are left out of the overall score.',
  },
];

/**
 * Native details/summary, so it works without JavaScript and with any screen
 * reader. Sharing a name makes it exclusive (one answer open at a time), and
 * ::details-content animates the height where the browser supports it.
 */
export function Faq() {
  return (
    <div className="divide-y divide-brand-line border-y border-brand-line">
      {faqs.map(({ q, a }, i) => (
        <details
          key={q}
          name="faq"
          open={i === 0}
          className="faq group [&_summary::-webkit-details-marker]:hidden"
        >
          <summary
            className={`flex min-h-[72px] cursor-pointer list-none items-center justify-between gap-4 rounded-lg py-4 text-left hover:text-brand-text group-open:text-brand-deep ${focusRing}`}
          >
            <span className="text-base font-bold tracking-tight sm:text-lg">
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
          <p className="max-w-xl pb-6 text-[15px] leading-relaxed text-slate-600 sm:pr-12">{a}</p>
        </details>
      ))}
    </div>
  );
}
