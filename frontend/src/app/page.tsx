import Link from 'next/link';
import { Manrope } from 'next/font/google';
import { ArrowRight } from 'lucide-react';

import { Faq } from '@/components/landing/Faq';
import { HowItWorks } from '@/components/landing/HowItWorks';
import { GitHubMark } from '@/components/landing/icons';
import { InterviewCall } from '@/components/landing/InterviewCall';
import { ScorecardMockup } from '@/components/landing/Mockups';
import { MotionProvider } from '@/components/landing/MotionProvider';
import { Reveal, TiltIn } from '@/components/landing/Reveal';
import { SiteHeader } from '@/components/landing/SiteHeader';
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

const GITHUB_URL = 'https://github.com/ispastro/InterviewAI';

export default function LandingPage() {
  return (
    <div id="top" className={`landing ${manrope.variable} min-h-screen bg-white font-display text-brand-ink antialiased`}>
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
            <Container className="pb-16 pt-16 text-center sm:pt-28">
              <Reveal>
                <span className="inline-flex items-center gap-2 rounded-full border border-brand-line bg-white/80 py-1 pl-1 pr-3 text-[13px] text-slate-600 backdrop-blur">
                  <span className="rounded-full bg-brand-ink px-2 py-0.5 font-mono text-[10.5px] font-medium uppercase tracking-wider text-white">
                    Beta
                  </span>
                  Bring your own AI key
                </span>
              </Reveal>
              <Reveal delay={0.05}>
                <h1
                  id="hero-title"
                  className="mx-auto mt-8 max-w-4xl text-[2.9rem] font-extrabold leading-[0.98] tracking-[-0.045em] text-brand-ink sm:text-7xl lg:text-[5.5rem]"
                >
                  Practise for the job
                  <br />
                  <GradientText>you actually want.</GradientText>
                </h1>
              </Reveal>
              <Reveal delay={0.1}>
                <p className="mx-auto mt-7 max-w-xl text-lg leading-relaxed text-slate-500 [text-wrap:balance] sm:text-xl">
                  Paste any job description. Your AI interviewer is ready in seconds.
                </p>
              </Reveal>
              <Reveal delay={0.15}>
                <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
                  <PrimaryButton href="/register">Get early access</PrimaryButton>
                  <SecondaryButton href="#how-it-works">See how it works</SecondaryButton>
                </div>
              </Reveal>
            </Container>

            {/* The interviewer, on a white-to-teal band with fine diagonal lines */}
            <div className="relative overflow-hidden">
              <div aria-hidden className="pointer-events-none absolute inset-0">
                <div className="absolute inset-0 bg-[linear-gradient(180deg,rgba(255,255,255,0)_0%,rgba(255,255,255,0)_28%,#CFF2EF_52%,#6FD3CC_74%,#21A79F_92%,#138A84_100%)]" />
                <div
                  className="absolute inset-0 [mask-image:linear-gradient(180deg,transparent_30%,black_75%)]"
                  style={{
                    backgroundImage:
                      'repeating-linear-gradient(118deg, rgba(255,255,255,0.55) 0 1px, transparent 1px 13px)',
                  }}
                />
              </div>
              <Container className="relative flex justify-center pb-24 pt-6 sm:pb-32">
                <TiltIn>
                  <InterviewCall />
                </TiltIn>
              </Container>
            </div>
          </section>

          {/* How it works */}
          <section id="how-it-works" aria-labelledby="how-title" className="scroll-mt-16 py-16 sm:py-28">
            <Container>
              <Reveal>
                <SectionHeading id="how-title" pill="How it works" title="Ready in" highlight="three steps" />
              </Reveal>
              <Reveal delay={0.1} className="mt-14">
                <HowItWorks />
              </Reveal>
            </Container>
          </section>

          {/* Feedback */}
          <section id="feedback" aria-labelledby="feedback-title" className="scroll-mt-16 border-y border-brand-line bg-brand-surface/60 py-16 sm:py-28">
            <Container>
              <div className="grid items-center gap-16 lg:grid-cols-2">
                <Reveal>
                  <SectionHeading
                    id="feedback-title"
                    pill="Feedback"
                    title="Know exactly"
                    highlight="what to work on"
                    description="Every skill the job asks for gets a score, backed by what you actually said."
                  />
                </Reveal>
                <Reveal delay={0.1}>
                  <ScorecardMockup />
                </Reveal>
              </div>
            </Container>
          </section>

          {/* FAQ */}
          <section id="faq" aria-labelledby="faq-title" className="scroll-mt-16 py-16 sm:py-28">
            <Container className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
              <Reveal>
                <SectionHeading id="faq-title" pill="FAQ" title="Good" highlight="questions" />
              </Reveal>
              <Reveal delay={0.1}>
                <Faq />
              </Reveal>
            </Container>
          </section>

          {/* Call to action */}
          <section aria-labelledby="cta-title" className="pb-16 sm:pb-24">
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
                    <div className="flex justify-center"><Eyebrow light>Free · Open source</Eyebrow></div>
                    <h2 id="cta-title" className="mx-auto mt-6 max-w-2xl text-3xl font-extrabold tracking-[-0.02em] text-white sm:text-[2.75rem] sm:leading-[1.1]">
                      Walk into your next interview prepared
                    </h2>
                    <div className="mt-9 flex flex-wrap justify-center gap-3">
                      <Link
                        href="/register"
                        className={`group inline-flex min-h-[44px] items-center gap-3 rounded-xl bg-white py-1.5 pl-5 pr-1.5 text-sm font-semibold text-brand-deep shadow-[0_10px_30px_-10px_rgba(0,0,0,0.5)] transition duration-200 hover:bg-brand-mist active:scale-[0.98] ${focusRing} focus-visible:ring-offset-brand-deep`}
                      >
                        Get early access
                        <span aria-hidden className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-deep">
                          <ArrowRight className="h-4 w-4 text-white transition duration-200 group-hover:translate-x-0.5" />
                        </span>
                      </Link>
                      <a
                        href={GITHUB_URL}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-white/20 px-5 text-sm font-semibold text-white transition duration-200 hover:bg-white/10 ${focusRing} focus-visible:ring-offset-brand-deep`}
                      >
                        <GitHubMark className="h-4 w-4" />
                        Star on GitHub
                      </a>
                    </div>
                  </div>
                </div>
              </Reveal>
            </Container>
          </section>
        </main>

        <footer className="border-t border-brand-line bg-brand-surface">
          <Container className="flex flex-col items-center justify-between gap-6 py-10 sm:flex-row">
            <a href="#top" aria-label="Back to top" className={`inline-flex rounded-lg ${focusRing}`}>
              <Logo />
            </a>
            <nav aria-label="Footer">
              <ul className="flex flex-wrap items-center justify-center gap-x-7 gap-y-3 text-sm text-slate-600">
                {[
                  ['How it works', '#how-it-works'],
                  ['Feedback', '#feedback'],
                  ['FAQ', '#faq'],
                ].map(([label, href]) => (
                  <li key={label}>
                    <a href={href} className={`rounded transition hover:text-brand-deep ${focusRing}`}>
                      {label}
                    </a>
                  </li>
                ))}
                <li>
                  <a
                    href={GITHUB_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label="InterviewMe on GitHub"
                    className={`flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 transition hover:bg-white hover:text-brand-deep ${focusRing}`}
                  >
                    <GitHubMark className="h-[18px] w-[18px]" />
                  </a>
                </li>
              </ul>
            </nav>
          </Container>
          <Container className="pointer-events-none select-none overflow-hidden">
            <p aria-hidden className="bg-gradient-to-b from-brand-deep/[0.16] to-brand-deep/[0.04] bg-clip-text pb-[0.12em] pt-4 text-center text-[16vw] font-extrabold leading-[1.05] tracking-[-0.055em] text-transparent lg:text-[176px]">
              InterviewMe
            </p>
          </Container>
          <div className="border-t border-brand-line">
            <Container className="flex flex-col items-center justify-between gap-3 py-6 text-xs text-slate-500 sm:flex-row">
              <p>&copy; {new Date().getFullYear()} InterviewMe</p>
            </Container>
          </div>
        </footer>
      </div>
      </MotionProvider>
    </div>
  );
}
