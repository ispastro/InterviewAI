import { AudioLines, FileText } from 'lucide-react';

const steps = [
  {
    title: 'Connect your AI key',
    text: 'Choose a provider and add your API key. We verify it and store it encrypted.',
  },
  {
    title: 'Paste the job post',
    text: 'Get a plan based on the skills in the role. Add your CV to personalise the questions.',
  },
  {
    title: 'Practise and improve',
    text: 'Answer questions and follow-ups. Get feedback that quotes your answers and shows what to work on.',
  },
];

export function HowItWorks() {
  return (
    <div className="mx-auto max-w-lg md:max-w-none">
      <ol className="grid gap-y-8 md:grid-cols-3">
        {steps.map(({ title, text }, index) => (
          <li key={title} className="relative pl-14 md:pl-0 md:pr-6 lg:pr-12">
            {index < steps.length - 1 && (
              <span
                aria-hidden
                className="absolute -bottom-6 left-5 top-12 w-px bg-brand-line md:right-2 md:bottom-auto md:left-14 md:top-5 md:h-px md:w-auto"
              />
            )}
            <span aria-hidden className="absolute left-0 top-0 grid size-10 place-items-center rounded-full bg-brand-mist font-mono text-sm font-semibold text-brand-text md:static">
              0{index + 1}
            </span>
            <h3 className="pt-1 text-xl font-bold tracking-tight text-brand-ink md:pt-5 lg:text-2xl">{title}</h3>
            <p className="mt-2 text-[15px] leading-relaxed text-slate-600 [text-wrap:pretty]">{text}</p>
          </li>
        ))}
      </ol>

      <figure className="mt-10 grid items-center gap-6 rounded-3xl bg-gradient-to-br from-brand-surface to-brand-mist p-6 md:mt-14 md:grid-cols-[1fr_auto_1fr] md:gap-8 lg:px-12 lg:py-9">
        <figcaption className="sr-only">How a job requirement becomes an interview question</figcaption>
        <div>
          <p className="flex items-center gap-2 text-sm font-semibold text-brand-deep">
            <FileText size={17} aria-hidden /> From the job post
          </p>
          <blockquote className="mt-3 leading-relaxed text-slate-600 lg:text-lg">
            “Build Python APIs and <mark className="rounded bg-teal-100 text-brand-deeper">optimise PostgreSQL queries</mark> for high-traffic services.”
          </blockquote>
        </div>
        <div aria-hidden className="flex h-px items-center justify-center gap-1 bg-brand-deep/10 md:h-12 md:bg-transparent">
          {[8, 14, 24, 12, 32, 44, 22, 34, 16, 10, 6].map((height, index) => (
            <span key={index} style={{ height }} className="hidden w-0.5 rounded-full bg-brand md:block" />
          ))}
        </div>
        <div>
          <p className="flex items-center gap-2 text-sm font-semibold text-brand-deep">
            <AudioLines size={18} aria-hidden /> Your interview question
          </p>
          <blockquote className="mt-3 font-semibold leading-relaxed text-brand-ink lg:text-lg">
            “A PostgreSQL query slows down as traffic grows. How would you find the cause?”
          </blockquote>
        </div>
      </figure>
    </div>
  );
}
