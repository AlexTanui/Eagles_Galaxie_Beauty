import { Background, Card, GhostButton, Pill, PrimaryButton, SiteHeader } from "@/components/ui";

export default function Page() {
  return (
    <main className="min-h-screen bg-[#0b0b0f] text-white overflow-hidden">
      <Background />
      <SiteHeader />

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-6 pt-16 sm:pt-20 pb-14 sm:pb-20 text-center">
        <div className="mx-auto inline-flex items-center gap-2 rounded-full bg-white/[0.06] px-4 py-2 ring-1 ring-white/10 shadow-[0_18px_70px_rgba(0,0,0,0.25)]">
          <span className="size-2 rounded-full bg-white/60" />
          <span className="text-xs sm:text-sm text-white/70">
            AI shade matching for real skin tones
          </span>
        </div>

        <h1 className="mt-7 font-extrabold tracking-tight text-[38px] leading-[1.08] sm:text-[52px] md:text-[76px] md:leading-[1.0] text-white/95">
          Find Your True Shade
          <br />
          Match Confidently,
          <br />
          Anywhere.
        </h1>

        <p className="mx-auto mt-5 max-w-3xl text-sm sm:text-base md:text-lg text-white/65 leading-relaxed">
          AI-powered skin tone and undertone intelligence that helps you choose
          the right foundation<span className="hidden md:inline"> without guesswork.</span>
        </p>

        <div className="mt-9 flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-4">
          <PrimaryButton href="/shade-match" label="Start Shade Match" />
          <GhostButton href="#how" label="See how it works" />
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-2.5">
          <Pill>6,600+ shades from 100+ brands</Pill>
          <Pill>Fair to deep skin tones</Pill>
          <Pill>Undertones + depth analysis</Pill>
          <Pill>AI shade assistant</Pill>
        </div>

        <div className="mt-12 mx-auto max-w-4xl">
          <Card className="p-5 sm:p-7">
            <div className="grid gap-4 md:grid-cols-3 items-stretch">
              <div className="md:col-span-2 rounded-2xl bg-black/30 ring-1 ring-white/10 p-5">
                <div className="text-left">
                  <div className="text-sm text-white/60">Live preview</div>
                  <div className="mt-2 text-lg sm:text-xl font-semibold text-white/90">
                    Upload → Analyse → Match
                  </div>
                  <p className="mt-2 text-white/60 text-sm leading-relaxed">
                    Confidence score, undertone label and your closest shades in one flow.
                  </p>

                  <div className="mt-4 flex flex-wrap gap-2">
                    {[
                      "Undertone detection",
                      "Skin depth (ITA°)",
                      "Photo quality checks",
                      "AI explanations",
                    ].map((t) => (
                      <span
                        key={t}
                        className="rounded-full bg-white/[0.06] ring-1 ring-white/10 px-3 py-1.5 text-xs text-white/65"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div className="rounded-2xl bg-white/[0.06] ring-1 ring-white/10 p-5 flex flex-col justify-between">
                <div>
                  <div className="text-sm text-white/60">Example match</div>
                  <div className="mt-2 text-2xl font-extrabold text-white/95">
                    92%
                  </div>
                  <div className="text-white/60 text-sm">confidence</div>

                  <div className="mt-4">
                    <div className="text-xs text-white/55">Undertone</div>
                    <div className="text-sm font-semibold text-white/85">
                      Neutral Olive
                    </div>
                  </div>
                </div>

                <div className="mt-6 rounded-xl bg-black/25 ring-1 ring-white/10 p-3">
                  <div className="text-xs text-white/55">Suggested shade</div>
                  <div className="text-sm font-semibold text-white/85">
                    Medium 3N
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="mx-auto max-w-6xl px-6 py-14 sm:py-20">
        <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-8">
          <div className="max-w-2xl">
            <h2 className="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight text-white/95">
              How It Works
            </h2>
            <p className="mt-3 text-white/60 leading-relaxed">
              A simple flow that feels premium. Built to be fast on mobile and consistent in different lighting.
            </p>
          </div>
        </div>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {[
            ["01", "Upload selfie", "Take a photo facing a window in daylight, then tap your cheek so we read the right spot."],
            ["02", "Answer a few questions", "Vein colour, jewellery and how you react to sun help confirm your undertone."],
            ["03", "Get your match", "See your closest shades and a confidence score, then ask the AI assistant anything."],
          ].map(([n, title, desc]) => (
            <Card key={n} className="p-6 hover:bg-white/[0.08] transition">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-white/[0.08] ring-1 ring-white/10 grid place-items-center font-semibold text-white/75">
                  {n}
                </div>
                <div className="text-lg font-bold text-white/90">{title}</div>
              </div>
              <p className="mt-4 text-white/60 leading-relaxed">{desc}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Waitlist */}
      <section id="start" className="mx-auto max-w-6xl px-6 py-16 sm:py-24">
        <Card className="p-8 sm:p-12 text-center">
          <h3 className="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight text-white/95">
            Stop Guessing Your Shade
          </h3>

          <p className="mt-4 text-white/65 leading-relaxed max-w-2xl mx-auto">
            Take a selfie, answer four quick questions, and get your depth, undertone and closest
            shades, with an AI assistant to answer your questions.
          </p>

          <div className="mt-8 flex flex-col sm:flex-row justify-center gap-3 sm:gap-4">
            <PrimaryButton href="/shade-match" label="Find My Shade" />
            <GhostButton href="#how" label="How it works" />
          </div>
        </Card>
      </section>

      {/* Footer */}
      <footer className="bg-[#07070a] border-t border-white/10">
        <div className="mx-auto max-w-6xl px-6 py-12 text-white/60 text-sm flex flex-col md:flex-row justify-between gap-4">
          <span>© {new Date().getFullYear()} Eagle Galaxies</span>
          <span>Built for real skin tones</span>
        </div>
      </footer>
    </main>
  );
}
