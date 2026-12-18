import { Check, CornerDownRight, Target } from 'lucide-react';
import type { ReactNode } from 'react';
import { InterviewCall } from './InterviewCall';

function Card({
  title,
  text,
  children,
  className = '',
}: {
  title: string;
  text: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`group relative flex flex-col overflow-hidden rounded-3xl bg-white ring-1 ring-brand-ink/[0.08] transition duration-300 hover:ring-brand/30 ${className}`}
    >
      <div aria-hidden className="relative flex-1">
        {children}
      </div>
      <div className="relative p-6 pt-5">
        <h3 className="text-[17px] font-semibold tracking-tight text-brand-ink">{title}</h3>
        <p className="mt-1.5 text-[15px] leading-relaxed text-slate-500">{text}</p>
      </div>
    </div>
  );
}

/** Platform capabilities as a bento grid: each card shows the capability, not an icon. */
export function PlatformBento() {
  return (
    <div className="grid gap-4 lg:grid-cols-3 lg:grid-rows-2">
      {/* The live interview */}
      <Card
        className="lg:row-span-2"
        title="A real conversation"
        text="Candidates speak or type. The interviewer listens, then asks what a good interviewer would ask next."
      >
        <div className="flex h-full min-h-[560px] items-center justify-center bg-[radial-gradient(80%_60%_at_50%_40%,#E3F6F4,transparent)] px-4 pt-10">
          <InterviewCall />
        </div>
      </Card>

      {/* Follow-ups */}
      <Card
        className="lg:col-span-2"
        title="Follows up on what was said"
        text="No fixed script. Vague answers get probed, strong ones get pushed further, just like your best interviewer."
      >
        <div className="space-y-2.5 bg-gradient-to-b from-brand-surface to-white px-6 pt-6 sm:px-8">
          <div className="max-w-md rounded-2xl rounded-tl-md bg-white px-4 py-3 text-[13.5px] text-slate-700 shadow-sm ring-1 ring-slate-100">
            We moved to an event-driven design, and that mostly solved it.
          </div>
          <div className="flex max-w-lg items-start gap-2 pl-6">
            <CornerDownRight className="mt-2.5 h-4 w-4 shrink-0 text-brand" />
            <div className="rounded-2xl rounded-tl-md bg-brand-deep px-4 py-3 text-[13.5px] text-white">
              &ldquo;Mostly&rdquo;: what still went wrong after the move, and how did you find out?
              <span className="mt-2 flex items-center gap-1.5 text-[11px] font-medium text-brand-bright">
                <Target className="h-3 w-3" /> Probing depth · Distributed systems
              </span>
            </div>
          </div>
        </div>
      </Card>

      {/* Mapped to the job */}
      <Card
        title="Every question has a reason"
        text="Each question traces back to a requirement or a culture value you set."
      >
        <div className="space-y-2 px-6 pt-6">
          {[
            ['Q4', 'Event queues', false],
            ['Q7', 'Ownership', true],
            ['Q9', 'PostgreSQL', false],
          ].map(([q, tag, culture]) => (
            <div key={q as string} className="flex items-center gap-3 rounded-xl px-3 py-2.5 ring-1 ring-slate-100">
              <span className="font-mono text-[11px] font-medium text-slate-400">{q}</span>
              <span className="h-px flex-1 bg-[repeating-linear-gradient(90deg,#CBD5E1_0_4px,transparent_4px_8px)]" />
              <span
                className={`rounded-md px-2 py-0.5 text-[11.5px] font-semibold ${
                  culture ? 'bg-brand-mist text-brand-text' : 'bg-slate-50 text-slate-600 ring-1 ring-slate-200'
                }`}
              >
                {tag}
              </span>
            </div>
          ))}
        </div>
      </Card>

      {/* Any time zone */}
      <Card title="Interviews while you sleep" text="Voice or text, on any device. Candidates finish when it suits them, not your calendar.">
        <ul className="space-y-2 px-6 pt-6">
          {[
            ['Lagos', '22:14', 'Mobile · voice'],
            ['Berlin', '06:52', 'Laptop · voice'],
            ['Austin', '23:40', 'Laptop · text'],
          ].map(([city, time, how]) => (
            <li key={city} className="flex items-center gap-3 rounded-xl px-3 py-2.5 ring-1 ring-slate-100">
              <span className="w-11 font-mono text-[12px] font-medium tabular-nums text-brand-ink">{time}</span>
              <span className="flex-1 text-[12.5px] text-slate-600">
                {city} <span className="text-slate-400">· {how}</span>
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10.5px] font-semibold text-emerald-700">
                <Check className="h-3 w-3" /> Done
              </span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
