import { Waveform } from '@/components/landing/Waveform';
import { ArrowDown, ArrowUp, ArrowUpRight } from 'lucide-react';
import { Manrope } from 'next/font/google';

import { Faq } from '@/components/landing/Faq';
import { HowItWorks } from '@/components/landing/HowItWorks';
import { DemoButton } from '@/components/landing/DemoButton';
import { ScorecardMockup } from '@/components/landing/Mockups';
import { MotionProvider } from '@/components/landing/MotionProvider';
import { Reveal } from '@/components/landing/Reveal';
import { GetStarted } from '@/components/landing/GetStarted';
import { SiteHeader } from '@/components/landing/SiteHeader';
import { GITHUB_URL, getStarCount } from '@/lib/github';
import {
  Container,
  Logo,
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

        <main id="main" className="-mt-[72px] sm:-mt-20">
          <section
            aria-labelledby="hero-title"
            className="relative isolate flex min-h-[100svh] flex-col items-center justify-center overflow-hidden bg-gradient-to-br from-brand-deep to-[#06222d] px-5 py-28 text-center text-white"
          >
            <Waveform immersive />
            <h1
              id="hero-title"
              className="mx-auto max-w-[11em] text-[clamp(2rem,10vw,6rem)] sm:text-[clamp(3.5rem,7vw,6rem)] font-extrabold leading-[1.06] tracking-[-0.05em] text-white [text-wrap:balance]"
            >
              Mock interviews for your role.
            </h1>
            <p className="mx-auto mt-5 max-w-lg text-base leading-relaxed text-teal-50 [text-wrap:balance] sm:text-lg">
              Paste a job post. Practise with your own AI key and get feedback tailored to the role.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2">
              <GetStarted light />
              <DemoButton />
            </div>
            <a
              href="#how-it-works"
              aria-label="Scroll to how it works"
              className={`absolute bottom-6 grid size-11 place-items-center rounded-full border border-white/25 text-teal-100 transition-colors hover:bg-white/10 ${focusRing}`}
            >
              <ArrowDown size={18} aria-hidden />
            </a>
          </section>

          {/* How it works */}
          <section id="how-it-works" aria-labelledby="how-title" className="scroll-mt-24 py-16 lg:py-20">
            <Container>
              <Reveal>
                <SectionHeading id="how-title" pill="How it works" align="center" title="Get started in" highlight="three steps" />
              </Reveal>
              <Reveal delay={0.1} className="mt-10 sm:mt-14">
                <HowItWorks />
              </Reveal>
            </Container>
          </section>

          {/* Feedback */}
          <section id="feedback" aria-labelledby="feedback-title" className="scroll-mt-24 border-y border-brand-line bg-brand-surface/60 py-16 sm:py-28">
            <Container>
              <div className="grid items-center gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16">
                <Reveal>
                  <SectionHeading
                    id="feedback-title"
                    pill="Feedback"
                    title="See what made"
                    highlight="your answer work."
                    description="Each skill rating comes with a quote from your interview and a specific way to improve. Select a skill in the sample report to see why it earned that score."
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
            <Container className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr] lg:gap-16">
              <Reveal>
                <SectionHeading id="faq-title" pill="FAQ" title="Before you" highlight="start." />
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
                <div className="relative isolate overflow-hidden rounded-[2rem] bg-gradient-to-br from-brand-deep to-[#06222d] px-5 py-14 text-center text-white sm:py-20">
                  <Waveform />
                  <h2 id="cta-title" className="mx-auto max-w-xl text-3xl font-extrabold leading-tight tracking-tight text-white [text-wrap:balance] sm:text-5xl">
                    Got a job post in mind?
                  </h2>
                  <p className="mx-auto mt-4 max-w-md text-base text-teal-50 [text-wrap:balance] sm:text-lg">
                    Turn it into a practice interview with your own AI key.
                  </p>
                  <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row sm:gap-6">
                    <GetStarted light />
                    <DemoButton />
                  </div>
                </div>
              </Reveal>
            </Container>
          </section>
        </main>

        <footer className="border-t border-brand-line bg-brand-surface">
          <Container className="py-8">
            <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
              <a href="#top" aria-label="InterviewMe, back to top" className={`rounded-lg ${focusRing}`}>
                <Logo />
              </a>
              <nav aria-label="Footer" className="grid w-full grid-cols-2 items-center gap-x-5 text-sm font-semibold text-slate-600 sm:flex sm:w-auto sm:gap-x-8">
                {[
                  ['How it works', '#how-it-works'],
                  ['Feedback', '#feedback'],
                  ['FAQ', '#faq'],
                  ['GitHub', GITHUB_URL],
                ].map(([label, href]) => (
                  <a key={href} href={href} className={`inline-flex min-h-11 items-center gap-1 rounded-lg hover:text-brand-text ${focusRing}`}>
                    {label}{href === GITHUB_URL && <ArrowUpRight size={15} aria-hidden />}
                  </a>
                ))}
              </nav>
            </div>
            <div className="mt-5 flex items-center justify-between border-t border-brand-line pt-4 text-xs text-slate-600">
              <p>&copy; {new Date().getFullYear()} InterviewMe</p>
              <a href="#top" className={`inline-flex min-h-11 items-center gap-2 rounded-lg font-semibold hover:text-brand-text ${focusRing}`}>
                Back to top <ArrowUp size={15} aria-hidden />
              </a>
            </div>
          </Container>
        </footer>
      </div>
      </MotionProvider>
    </div>
  );
}
