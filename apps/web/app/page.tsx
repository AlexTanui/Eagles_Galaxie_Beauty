import Navbar from "./Navbar";
import PrimaryButton from "./PrimaryButton";

export default function Home() {
  return (
    <main className="min-h-screen">
      <Navbar />

      {/* HERO */}
      <section className="mx-auto max-w-6xl px-6 pt-10 pb-24">
        <div className="text-center">
          <h1 className="font-extrabold tracking-tight text-[44px] leading-[1.05] md:text-[84px] md:leading-[1.02]">
            Find Your True Shade
            <br />
            Match Confidently,
            <br />
            Anywhere.
          </h1>

          <p className="mx-auto mt-6 max-w-3xl text-base md:text-lg text-black/60">
            AI-Powered skin tone and undertones intelligence that helps you choose the right foundation
            <br className="hidden md:block" />
            without guesswork.
          </p>

          <div className="mt-10 flex justify-center">
            <PrimaryButton href="/shade-match" label="Start Shade Match" />
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="mx-auto max-w-6xl px-6 py-20">
        <h2 className="text-4xl md:text-6xl font-extrabold tracking-tight">How It Works</h2>

        <div className="mt-14 space-y-14">
          {[
            ["01", "Upload selfie", "Take a quick photo in natural lighting."],
            ["02", "Answer a few questions", "We analyse undertones, depth, and skin behaviour."],
            ["03", "Get your match", "Receive trusted shade recommendations across inclusive brands."],
          ].map(([n, title, desc]) => (
            <div key={n} className="flex items-start gap-8">
              <div className="w-12 shrink-0">
                <div className="inline-flex items-center justify-center rounded-lg bg-black/5 px-3 py-2 text-sm font-semibold text-black/60">
                  {n}
                </div>
              </div>

              <div>
                <div className="text-2xl md:text-3xl font-bold">{title}</div>
                <div className="mt-2 text-base text-black/55">{desc}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* CTA STRIP */}
      <section className="py-24">
        <div className="mx-auto max-w-6xl px-6 text-center">
          <h3 className="text-4xl md:text-6xl font-extrabold tracking-tight">Stop Guessing Your Shade</h3>
          <p className="mt-6 text-base md:text-lg text-black/60">
            Join the waitlist to be first to try Eagle Galaxies&apos; AI-powered shade
            <br className="hidden md:block" />
            matching.
          </p>

          <div className="mt-10 flex justify-center">
            <PrimaryButton href="/shade-match" label="Join The Waitlist" />
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="bg-black text-white">
        <div className="mx-auto max-w-6xl px-6 py-14 grid md:grid-cols-3 gap-10 items-start">
          <div className="flex items-center gap-4">
            <div className="size-14 rounded-xl bg-white/10" />
            <div className="font-semibold tracking-wide text-white/80">EAGLE GALAXIES</div>
          </div>

          <div>
            <div className="text-white/70 font-semibold mb-3">Text</div>
            <div className="space-y-2 text-white/45">
              <div>Privacy Policy</div>
              <div>Terms &amp; Conditions</div>
            </div>
          </div>

          <div>
            <div className="text-white/70 font-semibold mb-3">All Pages</div>
            <div className="space-y-2 text-white/45">
              <div>About us</div>
              <div>Contact us</div>
            </div>
          </div>
        </div>
      </footer>
    </main>
  );
}
