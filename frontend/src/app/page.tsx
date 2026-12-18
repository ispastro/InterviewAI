import Link from 'next/link';
import { Manrope } from 'next/font/google';
import {
  ArrowRight,
  BarChart3,
  Building2,
  Check,
  CheckCircle2,
  ClipboardCheck,
  EyeOff,
  FileSearch,
  ListTree,
  ListChecks,
  MessageSquareQuote,
  Minus,
  ScrollText,
  UserCheck,
  Users,
} from 'lucide-react';

import { DashboardMockup } from '@/components/landing/DashboardMockup';
import { Faq } from '@/components/landing/Faq';
import { GitHubMark } from '@/components/landing/icons';
import { InterviewCall } from '@/components/landing/InterviewCall';
import { ScorecardMockup } from '@/components/landing/Mockups';
import { MotionProvider } from '@/components/landing/MotionProvider';
import { Reveal, TiltIn } from '@/components/landing/Reveal';
import { SiteHeader } from '@/components/landing/SiteHeader';
import { WhyChoose } from '@/components/landing/WhyChoose';
import {
  Container,
  GradientText,
  Logo,
  Eyebrow,
  PrimaryButton,
  SecondaryButton,
  SectionHeading,
  focusRing,
} from '@/components/landing/ui';

const manrope = Manrope({ subsets: ['latin'], display: 'swap', variable: '--font-manrope' });

const trustPoints = [
  { icon: ListChecks, label: 'Structured rubrics' },
  { icon: UserCheck, label: 'Human in the loop' },
  { icon: EyeOff, label: 'No face or emotion analysis' },
  { icon: Building2, label: 'Data isolated per company' },
];

const guarantees = [
  { value: '1', unit: 'rubric', text: 'per role, applied to every candidate the same way' },
  { value: '100%', unit: 'of scores', text: 'cite the candidate’s own words as evidence' },
  { value: '0', unit: 'biometrics', text: 'no face, voice-tone or emotion analysis, ever' },
  { value: '24/7', unit: 'availability', text: 'candidates interview when it suits them' },
];

const insightPoints = [
  {
    icon: ClipboardCheck,
    title: 'Rubric-based evaluation',
    text: 'Answers are scored against behaviour-anchored rubrics for each competency.',
  },
  {
    icon: MessageSquareQuote,
    title: 'Evidence for every score',
    text: 'Each score quotes what the candidate said, so you can check the reasoning.',
  },
  {
    icon: BarChart3,
    title: 'Fair comparisons',
    text: 'Same role, same competencies, same scale: shortlists you can stand behind.',
  },
];

const steps = [
  {
    icon: FileSearch,
    title: 'Describe the role',
    text: 'Paste the job description, the must-have skills and the culture values that matter to your team.',
  },
  {
    icon: ListTree,
    title: 'Get an interview plan',
    text: 'Competencies, questions and scoring rubrics are generated for the role. Adjust anything before going live.',
  },
  {
    icon: Users,
    title: 'Invite candidates',
    text: 'Send a link. Candidates take a conversational interview whenever it suits them, on any device.',
  },
  {
    icon: CheckCircle2,
    title: 'Review and decide',
    text: 'Read scorecards with quotes, compare a shortlist, and clear the review queue for anything uncertain.',
  },
];

const comparison = [
  { label: 'Same questions and rubric for every candidate', phone: false, us: true },
  { label: 'Follow-ups based on each answer', phone: true, us: true },
  { label: 'Verbatim evidence behind every score', phone: false, us: true },
  { label: 'Available outside office hours', phone: false, us: true },
  { label: 'Probes your culture values explicitly', phone: 'Sometimes', us: true },
  { label: 'A person makes the final decision', phone: true, us: true },
];

function Cell({ value }: { value: boolean | string }) {
  if (typeof value === 'string') return <span className="text-sm font-medium text-slate-500">{value}</span>;
  return value ? (
    <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-brand-mist">
      <Check className="h-4 w-4 text-brand-text" aria-label="Yes" />
    </span>
  ) : (
    <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-slate-100">
      <Minus className="h-4 w-4 text-slate-400" aria-label="No" />
    </span>
  );
}

export default function LandingPage() {
  return (
    <div className={`landing ${manrope.variable} min-h-screen bg-white font-display text-brand-ink antialiased`}>
      <a
        href="#main"
        className="sr-only z-[60] rounded-lg bg-brand-deep px-4 py-2 text-sm font-semibold text-white focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
      >
        Skip to content
      </a>

      <MotionProvider>
      <div className="relative isolate">
        {/* Hero backdrop: white canvas, faint grid, one soft glow */}
        <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[1100px] overflow-hidden">
          <div
            className="absolute inset-0 [mask-image:radial-gradient(60%_55%_at_50%_10%,black,transparent)]"
            style={{
              backgroundImage:
                'linear-gradient(to right, rgba(11,26,30,0.045) 1px, transparent 1px), linear-gradient(to bottom, rgba(11,26,30,0.045) 1px, transparent 1px)',
              backgroundSize: '64px 64px',
            }}
          />
          <div className="absolute left-1/2 top-[520px] h-[520px] w-[900px] -translate-x-1/2 rounded-full bg-[radial-gradient(closest-side,rgba(61,214,208,0.28),transparent)] blur-2xl" />
        </div>

        <SiteHeader />

        <main id="main">
          {/* Hero */}
          <section aria-labelledby="hero-title" className="relative">
            <Container className="pb-20 pt-16 text-center sm:pt-28">
              <Reveal>
                <a
                  href="#how-it-works"
                  className={`group inline-flex items-center gap-2 rounded-full border border-brand-line bg-white/80 py-1 pl-1 pr-3 text-[13px] text-slate-600 backdrop-blur transition hover:border-brand/40 ${focusRing}`}
                >
                  <span className="rounded-full bg-brand-ink px-2 py-0.5 font-mono text-[10.5px] font-medium uppercase tracking-wider text-white">
                    Beta
                  </span>
                  Interview plans built from your job and culture
                  <ArrowRight className="h-3.5 w-3.5 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-brand-text" aria-hidden />
                </a>
              </Reveal>
              <Reveal delay={0.05}>
                <h1
                  id="hero-title"
                  className="mx-auto mt-8 max-w-4xl text-[2.9rem] font-extrabold leading-[0.98] tracking-[-0.045em] text-brand-ink sm:text-7xl lg:text-[5.5rem]"
                >
                  Interview everyone.
                  <br />
                  <GradientText>Hire on evidence.</GradientText>
                </h1>
              </Reveal>
              <Reveal delay={0.1}>
                <p className="mx-auto mt-7 max-w-xl text-lg leading-relaxed text-slate-500 [text-wrap:balance] sm:text-xl">
                  An AI interviewer that runs structured conversations tailored to your job and culture, and shows you the
                  words behind every score.
                </p>
              </Reveal>
              <Reveal delay={0.15}>
                <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
                  <PrimaryButton href="/register">Start for free</PrimaryButton>
                  <SecondaryButton href="#platform">See it in action</SecondaryButton>
                </div>
              </Reveal>
              <Reveal delay={0.2}>
                <ul className="mx-auto mt-8 flex flex-wrap justify-center gap-x-5 gap-y-2 font-mono text-[11.5px] uppercase tracking-wider text-slate-400">
                  {trustPoints.map(({ label }) => (
                    <li key={label} className="inline-flex items-center gap-1.5">
                      <Check className="h-3.5 w-3.5 text-brand" aria-hidden /> {label}
                    </li>
                  ))}
                </ul>
              </Reveal>
            </Container>

            {/* Product showcase */}
            <Container className="relative">
              <TiltIn>
                <div id="platform" className="relative scroll-mt-24">
                  <div className="relative rounded-[1.4rem] bg-gradient-to-b from-white/70 to-white/30 p-2 ring-1 ring-brand-ink/[0.07] backdrop-blur-sm [mask-image:linear-gradient(to_bottom,black_70%,transparent)]">
                    <div className="rounded-2xl bg-gradient-to-b from-brand/30 via-brand-line to-transparent p-px">
                      <DashboardMockup />
                    </div>
                  </div>
                </div>
              </TiltIn>
            </Container>
          </section>

          {/* Guarantees */}
          <section aria-label="Product guarantees" className="pb-8 pt-4">
            <Container>
              <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-2xl bg-brand-line ring-1 ring-brand-line lg:grid-cols-4">
                {guarantees.map((g, i) => (
                  <Reveal key={g.unit} delay={i * 0.05} className="bg-white p-5 sm:p-6">
                    <dt className="text-sm font-medium text-slate-500">
                      <span className="block text-4xl font-extrabold tracking-tight tabular-nums text-brand-ink">
                        <GradientText>{g.value}</GradientText>
                      </span>
                      <span className="mt-2 block font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-slate-400">{g.unit}</span>
                    </dt>
                    <dd className="mt-1 text-sm leading-relaxed text-slate-600">{g.text}</dd>
                  </Reveal>
                ))}
              </dl>
            </Container>
          </section>

          {/* Conversational interviews */}
          <section aria-labelledby="platform-title" className="py-24 sm:py-32">
            <Container>
              <Reveal className="flex flex-wrap items-end justify-between gap-6">
                <SectionHeading
                  id="platform-title"
                  pill="Platform"
                  note="01"
                  highlight="Human-like"
                  rest="interviews for every candidate"
                  description="The AI interviewer listens, adapts and follows up on what each candidate says, like your best interviewer on their best day."
                />
                <PrimaryButton href="/register">See the platform</PrimaryButton>
              </Reveal>
              <Reveal delay={0.1} className="mt-16 sm:mt-20">
                <InterviewCall />
              </Reveal>
            </Container>
          </section>

          {/* Insights */}
          <section aria-labelledby="insights-title" className="pb-24 sm:pb-28">
            <Container>
              <div className="grid items-center gap-16 lg:grid-cols-2">
                <Reveal>
                  <SectionHeading
                    id="insights-title"
                    pill="Hiring intelligence"
                    note="02"
                    title="From conversation"
                    highlight="to clear evidence"
                    description="After every interview your team gets a scorecard per competency, the quotes behind each score, and a clear recommendation, or a flag for human review when the AI isn't sure."
                  />
                  <ul className="mt-9 space-y-6">
                    {insightPoints.map(({ icon: Icon, title, text }) => (
                      <li key={title} className="flex gap-4">
                        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-mist ring-1 ring-brand-line">
                          <Icon className="h-5 w-5 text-brand-text" aria-hidden />
                        </span>
                        <div>
                          <h3 className="text-base font-semibold text-brand-ink">{title}</h3>
                          <p className="mt-0.5 text-[15px] leading-relaxed text-slate-600">{text}</p>
                        </div>
                      </li>
                    ))}
                  </ul>
                </Reveal>
                <Reveal delay={0.1}>
                  <ScorecardMockup />
                </Reveal>
              </div>
            </Container>
          </section>

          {/* How it works */}
          <section id="how-it-works" aria-labelledby="how-title" className="scroll-mt-16 border-y border-brand-line bg-brand-surface/60 py-24 sm:py-32">
            <Container>
              <Reveal>
                <SectionHeading
                  id="how-title"
                  align="center"
                  pill="How it works"
                  note="03"
                  title="Tailored to"
                  highlight="your job and culture"
                  description="No generic question banks. Every interview is planned around the role you're hiring for and the way your team works."
                />
              </Reveal>
              <ol className="relative mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
                <span
                  aria-hidden
                  className="absolute left-[12%] right-[12%] top-[46px] hidden h-px bg-[repeating-linear-gradient(90deg,#9FDCD8_0_6px,transparent_6px_12px)] lg:block"
                />
                {steps.map(({ icon: Icon, title, text }, i) => (
                  <Reveal key={title} delay={i * 0.06} className="relative">
                    <li className="h-full rounded-2xl bg-white p-6 shadow-[0_18px_40px_-28px_rgba(11,26,30,0.4)] ring-1 ring-brand-line transition duration-300 hover:-translate-y-1 hover:shadow-[0_26px_50px_-28px_rgba(8,54,64,0.5)]">
                      <div className="flex items-center justify-between">
                        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-brand to-brand-deep shadow-[inset_0_1px_0_rgba(255,255,255,0.25)]">
                          <Icon className="h-5 w-5 text-white" aria-hidden />
                        </span>
                        <span className="text-xs font-bold tabular-nums tracking-widest text-slate-400">
                          STEP {String(i + 1).padStart(2, '0')}
                        </span>
                      </div>
                      <h3 className="mt-6 text-[17px] font-semibold tracking-tight text-brand-ink">{title}</h3>
                      <p className="mt-2 text-[15px] leading-relaxed text-slate-600">{text}</p>
                    </li>
                  </Reveal>
                ))}
              </ol>
            </Container>
          </section>

          {/* Comparison */}
          <section aria-labelledby="compare-title" className="py-24 sm:py-32">
            <Container className="grid items-center gap-14 lg:grid-cols-[0.85fr_1.15fr]">
              <Reveal>
                <SectionHeading
                  id="compare-title"
                  pill="Compared"
                  note="04"
                  title="Better than a"
                  highlight="phone screen"
                  description="Keep the human judgement. Lose the inconsistency, the scheduling and the notes written from memory."
                />
              </Reveal>
              <Reveal delay={0.1}>
                <div className="overflow-hidden rounded-3xl bg-white ring-1 ring-brand-line shadow-[0_24px_60px_-40px_rgba(8,54,64,0.5)]">
                  <table className="w-full text-left">
                    <caption className="sr-only">Phone screens compared with InterviewMe</caption>
                    <thead>
                      <tr className="border-b border-brand-line text-sm">
                        <th scope="col" className="px-5 py-4 font-semibold text-slate-500">
                          <span className="sr-only">Capability</span>
                        </th>
                        <th scope="col" className="w-28 px-3 py-4 text-center font-semibold text-slate-500">
                          Phone screen
                        </th>
                        <th scope="col" className="w-32 bg-brand-mist/60 px-3 py-4 text-center font-bold text-brand-deep">
                          InterviewMe
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-line/70">
                      {comparison.map((row) => (
                        <tr key={row.label}>
                          <th scope="row" className="px-5 py-4 text-[15px] font-medium text-brand-ink">
                            {row.label}
                          </th>
                          <td className="px-3 py-4 text-center">
                            <Cell value={row.phone} />
                          </td>
                          <td className="bg-brand-mist/60 px-3 py-4 text-center">
                            <Cell value={row.us} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Reveal>
            </Container>
          </section>

          {/* Why organizations choose us */}
          <section id="why" aria-labelledby="why-title" className="scroll-mt-16 border-y border-brand-line bg-brand-surface/60 py-24 sm:py-32">
            <Container>
              <Reveal>
                <SectionHeading
                  id="why-title"
                  pill="For hiring teams"
                  note="05"
                  title="Why organizations choose"
                  highlight="InterviewMe"
                />
              </Reveal>
              <Reveal delay={0.1} className="mt-12">
                <WhyChoose />
              </Reveal>
            </Container>
          </section>

          {/* FAQ */}
          <section id="faq" aria-labelledby="faq-title" className="scroll-mt-16 py-24 sm:py-32">
            <Container className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
              <Reveal>
                <SectionHeading
                  id="faq-title"
                  pill="FAQ"
                  note="06"
                  title="Questions hiring teams"
                  highlight="ask us"
                  description="Fairness, privacy and control matter more than features. Here is how we handle them."
                />
              </Reveal>
              <Reveal delay={0.1}>
                <Faq />
              </Reveal>
            </Container>
          </section>

          {/* Call to action */}
          <section aria-labelledby="cta-title" className="pb-24">
            <Container>
              <Reveal>
                <div className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-brand-deep via-[#0B4652] to-brand-deeper px-6 py-16 text-center sm:px-16 sm:py-20">
                  <div aria-hidden className="pointer-events-none absolute -top-32 left-1/2 h-72 w-[40rem] -translate-x-1/2 rounded-full bg-brand-bright/25 blur-3xl" />
                  <div
                    aria-hidden
                    className="pointer-events-none absolute inset-0 opacity-[0.07]"
                    style={{
                      backgroundImage:
                        'linear-gradient(to right, white 1px, transparent 1px), linear-gradient(to bottom, white 1px, transparent 1px)',
                      backgroundSize: '44px 44px',
                    }}
                  />
                  <div className="relative">
                    <div className="flex justify-center"><Eyebrow light>Free while in beta</Eyebrow></div>
                    <h2 id="cta-title" className="mx-auto mt-6 max-w-2xl text-3xl font-extrabold tracking-[-0.02em] text-white sm:text-[2.75rem] sm:leading-[1.1]">
                      Your next great hire is one conversation away
                    </h2>
                    <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-white/75">
                      Set up your first role, invite candidates, and review evidence-backed scorecards without adding
                      hours to your team&rsquo;s week.
                    </p>
                    <div className="mt-9 flex flex-wrap justify-center gap-3">
                      <PrimaryButton href="/register">Create your first role</PrimaryButton>
                      <Link
                        href="/login"
                        className={`inline-flex min-h-[44px] items-center rounded-xl border border-white/20 px-5 text-sm font-semibold text-white transition duration-200 hover:bg-white/10 ${focusRing} focus-visible:ring-offset-brand-deep`}
                      >
                        Log in
                      </Link>
                    </div>
                  </div>
                </div>
              </Reveal>
            </Container>
          </section>
        </main>

        <footer className="border-t border-brand-line bg-brand-surface">
          <Container className="grid gap-10 py-14 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr]">
            <div>
              <Logo />
              <p className="mt-4 max-w-xs text-sm leading-relaxed text-slate-600">
                AI-assisted interviews for hiring teams, tailored to every job, with a human in the loop.
              </p>
            </div>
            {[
              {
                title: 'Product',
                links: [
                  ['Platform', '#platform'],
                  ['How it works', '#how-it-works'],
                  ['Why us', '#why'],
                ],
              },
              {
                title: 'Trust',
                links: [
                  ['Fairness', '#why'],
                  ['Privacy', '#faq'],
                  ['FAQ', '#faq'],
                ],
              },
              {
                title: 'Account',
                links: [
                  ['Log in', '/login'],
                  ['Get started', '/register'],
                  ['GitHub', 'https://github.com/ispastro/InterviewAI'],
                ],
              },
            ].map((col) => (
              <nav key={col.title} aria-label={col.title}>
                <h3 className="text-sm font-semibold text-brand-ink">{col.title}</h3>
                <ul className="mt-4 space-y-2.5">
                  {col.links.map(([label, href]) => (
                    <li key={label}>
                      <a
                        href={href}
                        {...(href.startsWith('http') ? { target: '_blank', rel: 'noopener noreferrer' } : {})}
                        className={`rounded text-sm text-slate-600 transition hover:text-brand-deep ${focusRing}`}
                      >
                        <span className="inline-flex items-center gap-1.5">
                          {label === 'GitHub' && <GitHubMark className="h-3.5 w-3.5" />}
                          {label}
                        </span>
                      </a>
                    </li>
                  ))}
                </ul>
              </nav>
            ))}
          </Container>
          <div className="border-t border-brand-line">
            <Container className="flex flex-col items-center justify-between gap-3 py-6 text-xs text-slate-500 sm:flex-row">
              <p>&copy; {new Date().getFullYear()} InterviewMe. All rights reserved.</p>
              <p className="inline-flex items-center gap-1.5">
                <ScrollText className="h-3.5 w-3.5" aria-hidden /> Every action audit-logged
              </p>
            </Container>
          </div>
        </footer>
      </div>
      </MotionProvider>
    </div>
  );
}
