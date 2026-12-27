import { ChevronDown } from 'lucide-react';
import { focusRing } from './ui';

const faqs = [
  {
    q: 'What does it cost?',
    a: 'InterviewMe is free. Your AI provider may charge for plans, practice interviews and feedback. The demo uses no API credits.',
  },
  {
    q: 'Which AI providers can I use?',
    a: 'Choose OpenAI, Anthropic, Groq, Google Gemini or OpenRouter, or connect an OpenAI-compatible endpoint.',
  },
  {
    q: 'How is my API key stored?',
    a: 'We encrypt your key before saving it. You can verify or delete it from the Keys page.',
  },
  {
    q: 'Do I need a CV?',
    a: 'No. The job post determines which skills you practise. Add a CV if you want questions tailored to your experience.',
  },
  {
    q: 'How are my answers scored?',
    a: 'The AI uses your plan’s scoring guide to rate each skill from 1 to 4. Only ratings supported by quotes from your answers count towards your overall score.',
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
            <span className="text-base font-semibold tracking-tight sm:text-lg">{q}</span>
            <ChevronDown
              aria-hidden
              size={20}
              className="shrink-0 text-brand-text group-open:rotate-180 motion-safe:transition-transform motion-safe:duration-200"
            />
          </summary>
          <p className="max-w-2xl pb-6 text-[15px] leading-relaxed text-slate-600 [text-wrap:pretty] sm:pr-6 sm:text-base">{a}</p>
        </details>
      ))}
    </div>
  );
}
