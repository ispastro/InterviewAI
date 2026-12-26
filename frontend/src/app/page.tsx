import { AudioLines, KeyRound } from 'lucide-react';
import { Manrope } from 'next/font/google';

import { Faq } from '@/components/landing/Faq';
import { HowItWorks } from '@/components/landing/HowItWorks';
import { InterviewCall } from '@/components/landing/InterviewCall';
import { ScorecardMockup } from '@/components/landing/Mockups';
import { MotionProvider } from '@/components/landing/MotionProvider';
import { Reveal, TiltIn } from '@/components/landing/Reveal';
import { Scribble } from '@/components/landing/Scribble';
import { GetStarted } from '@/components/landing/GetStarted';
import { SiteHeader } from '@/components/landing/SiteHeader';
import { getStarCount } from '@/lib/github';
import {
  Container,
  GradientText,
  Logo,
  Eyebrow,
  SecondaryButton,
  SectionHeading,
  focusRing,
} from '@/components/landing/ui';

const manrope = Manrope({ subsets: ['latin'], display: 'swap', variable: '--font-manrope' });

export default async function LandingPage() {
  const stars = await getStarCount();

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
        <SiteHeader stars={stars} />

        <main id="main">
          <section aria-labelledby="hero-title" className="relative isolate overflow-hidden border-b border-brand-line">
            <Container className="grid items-center gap-14 pt-12 sm:pt-16 lg:grid-cols-[1.35fr_1fr] lg:gap-6 lg:py-24">
              <div className="text-center lg:text-left">
                <p className="inline-flex items-center gap-2 rounded-full bg-brand-mist px-3.5 py-1.5 text-xs font-bold text-brand-deep">
                  <AudioLines aria-hidden className="h-4 w-4 text-brand-text" />
                  AI interview prep for developers
                </p>
                <h1
                  id="hero-title"
                  className="mt-6 text-[clamp(2rem,10vw,4.5rem)] font-extrabold leading-[1.06] tracking-[-0.06em] lg:text-[clamp(4rem,6.45vw,4.75rem)]"
                >
                  Mock interviews
                  <br />
                  for <span className="relative inline-block">
                    <GradientText>your role.</GradientText>
                    <Scribble className="text-brand-bright" />
                  </span>
                </h1>
                <p className="mx-auto mt-7 max-w-[29rem] text-base leading-relaxed text-slate-600 [text-wrap:pretty] sm:text-lg lg:mx-0">
                  Paste a job post. Practise questions tailored to the role and get specific feedback on your answers.
                </p>
                <div className="mt-8 flex flex-wrap items-center justify-center gap-3 max-[399px]:flex-col max-[399px]:[&>a]:w-full max-[399px]:[&>a]:justify-center lg:justify-start">
                  <GetStarted />
                  <SecondaryButton href="#interview-preview">Try the demo</SecondaryButton>
                </div>
                <p className="mt-4 flex items-center justify-center gap-2 text-xs font-medium text-slate-600 lg:justify-start">
                  <KeyRound aria-hidden className="h-3.5 w-3.5" />
                  Use your own AI key for practice.
                </p>
              </div>

              <div id="interview-preview" tabIndex={-1} className="relative flex min-w-0 scroll-mt-28 items-center justify-center pb-16 focus:outline-none lg:pb-0 group">
                <div aria-hidden className="pointer-events-none absolute -z-10 grid size-[48rem] place-items-center rounded-full bg-[radial-gradient(circle,#9DE8E1_0%,#DCF8F5_40%,transparent_70%)]">
                  {[420, 510, 600, 690].map((size) => (
                    <div key={size} style={{ width: size, height: size }} className="absolute rounded-full border border-brand/[0.15]" />
                  ))}
                </div>
                <TiltIn className="rounded-[2rem] group-target:ring-2 group-target:ring-brand group-target:ring-offset-4">
                  <InterviewCall />
                </TiltIn>
              </div>
            </Container>
          </section>

          {/* How it works */}
          <section id="how-it-works" aria-labelledby="how-title" className="scroll-mt-24 py-16 sm:py-28">
            <Container>
              <Reveal>
                <SectionHeading id="how-title" pill="How it works" title="Three steps to" highlight="your first mock" />
              </Reveal>
              <Reveal delay={0.1} className="mt-14">
                <HowItWorks />
              </Reveal>
            </Container>
          </section>

          {/* Feedback */}
          <section id="feedback" aria-labelledby="feedback-title" className="scroll-mt-24 border-y border-brand-line bg-brand-surface/60 py-16 sm:py-28">
            <Container>
              <div className="grid items-center gap-16 lg:grid-cols-2">
                <Reveal>
                  <SectionHeading
                    id="feedback-title"
                    pill="Feedback"
                    title="See your"
                    highlight="weak spots"
                    description="A score per skill, so you know what to practise next."
                  />
                </Reveal>
                <Reveal delay={0.1}>
                  <ScorecardMockup />
                </Reveal>
              </div>
            </Container>
          </section>

          {/* FAQ */}
          <section id="faq" aria-labelledby="faq-title" className="scroll-mt-24 py-16 sm:py-28">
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
                      Walk into your next interview ready
                    </h2>
                  </div>
                </div>
              </Reveal>
            </Container>
          </section>
        </main>

        <footer className="border-t border-brand-line bg-brand-surface">
          <Container className="flex items-center justify-between gap-4 py-6">
            <a href="#top" aria-label="InterviewMe, back to top" className={`inline-flex rounded-lg ${focusRing}`}>
              <Logo markOnly />
            </a>
            <p className="text-xs text-slate-500">&copy; {new Date().getFullYear()} InterviewMe</p>
          </Container>
          <Container className="pointer-events-none select-none overflow-hidden">
            <p aria-hidden className="bg-gradient-to-b from-brand-deep/[0.16] to-brand-deep/[0.04] bg-clip-text pb-[0.12em] text-center text-[16vw] font-extrabold leading-[1.05] tracking-[-0.055em] text-transparent lg:text-[176px]">
              InterviewMe
            </p>
          </Container>
        </footer>
      </div>
      </MotionProvider>
    </div>
  );
}
