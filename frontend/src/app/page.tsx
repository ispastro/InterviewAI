import Link from 'next/link';
import {
  BarChart3,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  FileSearch,
  ListChecks,
  MessageSquareQuote,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Users,
  Wand2,
} from 'lucide-react';

import { DashboardMockup } from '@/components/landing/DashboardMockup';
import { InterviewCallMockup, ScorecardMockup } from '@/components/landing/Mockups';
import { WhyChoose } from '@/components/landing/WhyChoose';
import {
  GradientText,
  Logo,
  Pill,
  PrimaryButton,
  SecondaryButton,
  SectionHeading,
} from '@/components/landing/ui';

const navLinks = [
  { label: 'Platform', href: '#platform' },
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Insights', href: '#insights' },
  { label: 'Why us', href: '#why' },
];

const trustPoints = [
  { icon: ListChecks, label: 'Structured rubrics' },
  { icon: UserCheck, label: 'Human in the loop' },
  { icon: ShieldCheck, label: 'No face or emotion analysis' },
  { icon: Building2, label: 'Data isolated per company' },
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
    title: 'Compare candidates fairly',
    text: 'Same role, same competencies, same scale: shortlists you can defend.',
  },
];

const steps = [
  {
    icon: FileSearch,
    title: 'Describe the role',
    text: 'Paste the job description, list the must-have skills and the culture values that matter to your team.',
  },
  {
    icon: Wand2,
    title: 'AI builds the interview plan',
    text: 'Competencies, questions and scoring rubrics are generated for the role. Review and adjust before going live.',
  },
  {
    icon: Users,
    title: 'Candidates interview anytime',
    text: 'Send a link. Candidates take a conversational interview when it suits them, on any device.',
  },
  {
    icon: CheckCircle2,
    title: 'Review evidence and decide',
    text: 'Get scorecards with quotes, a shortlist, and a review queue for anything the AI was unsure about.',
  },
];

export default function LandingPage() {
  return (
    <div className="landing min-h-screen bg-white text-[#0F1B1F]" style={{ fontFamily: 'Manrope, ui-sans-serif, system-ui, sans-serif' }}>
      {/* Navigation */}
      <header className="sticky top-0 z-50 border-b border-slate-100 bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3.5">
          <Link href="/" aria-label="InterviewMe home">
            <Logo />
          </Link>
          <nav className="hidden items-center gap-8 md:flex">
            {navLinks.map((link) => (
              <a key={link.href} href={link.href} className="text-sm font-medium text-slate-600 transition hover:text-[#0E4F5C]">
                {link.label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-5">
            <Link href="/login" className="hidden text-sm font-semibold text-[#0F1B1F] hover:text-[#0E4F5C] sm:block">
              Login
            </Link>
            <PrimaryButton href="/register">Get started</PrimaryButton>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden bg-[#F6F9F9]">
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(61,214,208,0.18),transparent_55%)]" />
          <div className="relative mx-auto max-w-4xl px-6 pb-16 pt-20 text-center sm:pt-24">
            <Pill icon={Sparkles} label="AI interviewer" note="Tailored to your job and culture" />
            <h1 className="mt-7 text-4xl font-bold leading-[1.08] tracking-tight sm:text-6xl">
              Interview Every Candidate
              <br className="hidden sm:block" /> with <GradientText>AI-Powered</GradientText> Precision
            </h1>
            <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              InterviewMe runs structured, conversational interviews built from your job requirements and company
              values, then scores every answer against a rubric, with the evidence to back it up.
            </p>
            <div className="mt-9 flex flex-wrap items-center justify-center gap-3">
              <PrimaryButton href="/register">Start hiring smarter</PrimaryButton>
              <SecondaryButton href="#how-it-works">See how it works</SecondaryButton>
            </div>

            <div className="relative mx-auto mt-14 max-w-2xl">
              <div className="absolute inset-x-10 -top-6 h-24 rounded-[100%] border-t-2 border-[#3DD6D0]/50 blur-[1px]" />
              <div className="absolute inset-x-16 -top-4 h-20 rounded-[100%] bg-[#3DD6D0]/10 blur-2xl" />
              <div className="relative flex flex-wrap justify-center gap-2.5 pt-6">
                {trustPoints.map(({ icon: Icon, label }) => (
                  <span
                    key={label}
                    className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600"
                  >
                    <Icon className="h-3.5 w-3.5 text-[#1FB5AD]" /> {label}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Product preview */}
        <section id="platform" className="relative">
          <div className="absolute inset-x-0 top-0 h-[420px] bg-[#F6F9F9]" />
          <div className="relative mx-auto max-w-6xl px-4 sm:px-6">
            <div className="relative overflow-hidden rounded-[2rem] bg-gradient-to-b from-[#BDEDEA] via-[#5CCFC9] to-[#1FA39C] px-3 pb-0 pt-10 sm:px-10 sm:pt-14">
              <div
                className="pointer-events-none absolute inset-0 opacity-25"
                style={{
                  backgroundImage:
                    'repeating-linear-gradient(135deg, rgba(255,255,255,0.7) 0 1px, transparent 1px 22px)',
                }}
              />
              <div className="relative translate-y-6">
                <DashboardMockup />
              </div>
            </div>
          </div>
        </section>

        {/* Conversational interviews */}
        <section className="mx-auto max-w-6xl px-6 pb-8 pt-28">
          <div className="flex flex-wrap items-end justify-between gap-6">
            <SectionHeading
              pill="Platform"
              note="Real conversations, not quizzes"
              highlight="Human-Like"
              rest="Interviews for Every Candidate"
              description="The AI interviewer listens, adapts and follows up on what each candidate says, just like your best interviewer on their best day."
            />
            <PrimaryButton href="/register">See the platform</PrimaryButton>
          </div>
          <div className="mt-20">
            <InterviewCallMockup />
          </div>
        </section>

        {/* Insights */}
        <section id="insights" className="mx-auto max-w-6xl px-6 py-24">
          <div className="grid items-center gap-16 lg:grid-cols-2">
            <div>
              <SectionHeading
                pill="Hiring intelligence"
                note="Explainable by default"
                title="From Conversation"
                highlight="to Clear Evidence"
                description="After every interview your team gets a scorecard per competency, the quotes behind each score, and a clear recommendation, or a flag for human review when the AI isn't sure."
              />
              <div className="mt-8 space-y-5">
                {insightPoints.map(({ icon: Icon, title, text }) => (
                  <div key={title} className="flex gap-4">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#E3F6F4]">
                      <Icon className="h-5 w-5 text-[#0E6F6B]" />
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-[#0F1B1F]">{title}</p>
                      <p className="mt-0.5 text-sm text-slate-500">{text}</p>
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-9">
                <PrimaryButton href="/register">Explore scorecards</PrimaryButton>
              </div>
            </div>
            <ScorecardMockup />
          </div>
        </section>

        {/* How it works */}
        <section id="how-it-works" className="bg-[#F6F9F9] py-24">
          <div className="mx-auto max-w-6xl px-6">
            <SectionHeading
              align="center"
              pill="How it works"
              note="Live in an afternoon"
              title="Tailored to"
              highlight="Your Job and Culture"
              description="No generic question banks. Every interview is planned around the role you're hiring for and the way your team works."
            />
            <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map(({ icon: Icon, title, text }, i) => (
                <div
                  key={title}
                  className="relative rounded-2xl border border-slate-100 bg-white p-6 shadow-[0_10px_30px_-16px_rgba(15,27,31,0.2)]"
                >
                  <div className="flex items-center justify-between">
                    <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#1FB5AD] to-[#0E4F5C]">
                      <Icon className="h-5 w-5 text-white" />
                    </span>
                    <span className="text-3xl font-bold text-slate-100">{String(i + 1).padStart(2, '0')}</span>
                  </div>
                  <p className="mt-5 font-semibold text-[#0F1B1F]">{title}</p>
                  <p className="mt-2 text-sm leading-relaxed text-slate-500">{text}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Why organizations choose us */}
        <section id="why" className="mx-auto max-w-6xl px-6 py-24">
          <SectionHeading
            pill="For hiring teams"
            note="Built for trust"
            title="Why Organizations Choose"
            highlight="InterviewMe"
          />
          <div className="mt-12">
            <WhyChoose />
          </div>
        </section>

        {/* Call to action */}
        <section className="mx-auto max-w-6xl px-6 pb-24">
          <div className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-[#0E4F5C] to-[#083640] px-8 py-16 text-center sm:px-16">
            <div className="pointer-events-none absolute -top-24 left-1/2 h-64 w-[36rem] -translate-x-1/2 rounded-full bg-[#3DD6D0]/25 blur-3xl" />
            <h2 className="relative text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Your next great hire is one conversation away
            </h2>
            <p className="relative mx-auto mt-4 max-w-xl text-[15px] text-white/70">
              Set up your first role, invite candidates, and review evidence-backed scorecards, without adding hours
              to your team&rsquo;s week.
            </p>
            <div className="relative mt-8 flex flex-wrap justify-center gap-3">
              <PrimaryButton href="/register">Get started free</PrimaryButton>
              <Link
                href="/login"
                className="inline-flex items-center rounded-xl border border-white/20 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                Login
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-100">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 py-8 sm:flex-row">
          <Logo />
          <p className="text-xs text-slate-500">
            &copy; {new Date().getFullYear()} InterviewMe. AI-assisted interviews with a human in the loop.
          </p>
          <a
            href="https://github.com/ispastro/InterviewAI"
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs font-semibold text-slate-600 hover:text-[#0E4F5C]"
          >
            GitHub
          </a>
        </div>
      </footer>
    </div>
  );
}
