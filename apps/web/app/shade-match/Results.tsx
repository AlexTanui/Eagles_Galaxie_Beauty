"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Card, GhostActionButton } from "@/components/ui";
import { askAssistant, deleteResults, type AnalyseResult, type ChatTurn, type ShadeRecommendation } from "@/lib/api";

const UNDERTONE_COPY: Record<string, string> = {
  cool: "Pink, red or rosy tones",
  neutral: "A balance of warm and cool",
  warm: "Golden, peachy or yellow tones",
  olive: "Green-grey with golden tones",
};

const SUGGESTIONS = [
  "Which shade should I buy if I'm between two?",
  "How do I test foundation in store?",
  "Will my shade change in summer?",
  "What does my undertone mean for concealer?",
];

function matchLabel(deltaE: number) {
  if (deltaE < 2) return "Very close";
  if (deltaE < 4) return "Close";
  if (deltaE < 7) return "Near";
  return "Distant";
}

function capitalise(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1).replace("-", " ");
}

function sourceOf(shade: ShadeRecommendation) {
  return shade.colour_source ?? (shade.verified ? "measured" : "reference");
}

function ShadeRow({ shade }: { shade: ShadeRecommendation }) {
  const source = sourceOf(shade);
  const isProduct = source !== "reference";
  const showCode = shade.shade_code && shade.shade_code !== shade.shade_name;
  return (
    <li className="flex items-center gap-4 rounded-2xl bg-black/25 ring-1 ring-white/10 p-3">
      <span
        aria-hidden
        className="size-12 shrink-0 rounded-xl ring-1 ring-white/20"
        style={{ backgroundColor: shade.hex }}
      />
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2 min-w-0">
          <span className="font-semibold text-white/90 truncate">
            {isProduct ? `${shade.brand} · ${shade.shade_name}` : shade.shade_name}
            {showCode && <span className="font-normal text-white/50"> ({shade.shade_code})</span>}
          </span>
          {source === "approximate" && (
            <span
              title="Colour taken from the retailer's swatch photo. Swatch before buying."
              className="shrink-0 rounded-full px-2 py-0.5 text-[10px] uppercase tracking-wide text-white/55 ring-1 ring-white/15"
            >
              Approx.
            </span>
          )}
        </div>
        <div className="text-xs text-white/50 truncate">
          {isProduct ? shade.product : "Reference shade"} · {shade.undertone}
        </div>
        {shade.description && (
          <div className="mt-0.5 text-xs text-white/40 truncate" title={shade.description}>
            {shade.description}
          </div>
        )}
      </div>
      <div className="text-right shrink-0">
        <div className="text-sm font-semibold text-white/85">{matchLabel(shade.delta_e)}</div>
        <div className="text-xs text-white/45">ΔE {shade.delta_e.toFixed(1)}</div>
      </div>
    </li>
  );
}

function AssistantPanel({ result }: { result: AnalyseResult }) {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return; // avoid a double request in React strict mode
    started.current = true;
    askAssistant(result.session_id, [])
      .then((reply) => setTurns([{ role: "assistant", content: reply }]))
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [result.session_id]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [turns, loading]);

  async function send(text: string) {
    const content = text.trim();
    if (!content || loading) return;
    const next: ChatTurn[] = [...turns, { role: "user", content }];
    setTurns(next);
    setDraft("");
    setError(null);
    setLoading(true);
    try {
      const reply = await askAssistant(result.session_id, next);
      setTurns([...next, { role: "assistant", content: reply }]);
    } catch (e) {
      setError((e as Error).message);
      setTurns(turns); // roll back so the user can retry
      setDraft(content);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="p-5 sm:p-6 flex flex-col">
      <div className="flex items-center gap-2">
        <span aria-hidden className="size-2 rounded-full bg-[#9b8eff] shadow-[0_0_12px_#9b8eff]" />
        <h3 className="font-bold text-white/90">AI shade assistant</h3>
      </div>

      <div className="mt-4 flex-1 space-y-3 max-h-[420px] overflow-y-auto pr-1" aria-live="polite">
        {turns.length === 0 && !loading && error && (
          <p className="text-sm text-white/70 leading-relaxed">{result.summary}</p>
        )}
        {turns.map((t, i) => (
          <div
            key={i}
            className={
              t.role === "assistant"
                ? "text-sm text-white/80 leading-relaxed whitespace-pre-wrap"
                : "ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-[#6d5bff]/80 px-4 py-2.5 text-sm text-white"
            }
          >
            {t.role === "assistant" ? t.content.replace(/\*\*(.+?)\*\*/g, "$1") : t.content}
          </div>
        ))}
        {loading && (
          <div className="text-sm text-white/50 animate-pulse">
            {turns.length === 0 ? "Reading your results…" : "Thinking…"}
          </div>
        )}
        {error && (
          <p role="alert" className="text-xs text-rose-300">
            {error}
          </p>
        )}
        <div ref={endRef} />
      </div>

      {turns.length > 0 && (
        <>
          {turns.length === 1 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => send(s)}
                  disabled={loading}
                  className="rounded-full bg-white/[0.06] ring-1 ring-white/10 px-3 py-1.5 text-xs text-white/70 hover:bg-white/[0.10] transition"
                >
                  {s}
                </button>
              ))}
            </div>
          )}
          <form
            className="mt-4 flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              send(draft);
            }}
          >
            <label htmlFor="assistant-input" className="sr-only">
              Ask the shade assistant
            </label>
            <input
              id="assistant-input"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              maxLength={2000}
              placeholder="Ask about your shades…"
              className="flex-1 rounded-full bg-black/30 ring-1 ring-white/10 px-4 py-2.5 text-sm text-white placeholder:text-white/35 outline-none focus:ring-[#9b8eff]"
            />
            <button
              type="submit"
              disabled={loading || !draft.trim()}
              className="rounded-full bg-white text-black px-5 text-sm font-semibold disabled:opacity-40"
            >
              Send
            </button>
          </form>
        </>
      )}
    </Card>
  );
}

function DeleteResultsButton({ sessionId, onDeleted }: { sessionId: string; onDeleted: () => void }) {
  const [state, setState] = useState<"idle" | "deleting" | "error">("idle");

  async function remove() {
    if (!window.confirm("Delete your shade results from our server? This can't be undone.")) return;
    setState("deleting");
    try {
      await deleteResults(sessionId);
      onDeleted();
    } catch {
      setState("error");
    }
  }

  return (
    <button
      type="button"
      onClick={remove}
      disabled={state === "deleting"}
      className="text-sm text-white/50 underline underline-offset-4 hover:text-white/80 disabled:opacity-50"
    >
      {state === "deleting" ? "Deleting…" : state === "error" ? "Couldn't delete. Try again" : "Delete my results"}
    </button>
  );
}

const METHOD_COPY: Record<string, string> = {
  face: "We found your face and measured both cheeks.",
  tap: "We measured the spot you tapped.",
  centre: "We couldn't find your face, so we measured the centre of the photo. Tap your cheek next time for a better reading.",
};

function MeasuredRegions({ photo, sampling }: { photo: File; sampling: NonNullable<AnalyseResult["sampling"]> }) {
  const url = useMemo(() => URL.createObjectURL(photo), [photo]);
  useEffect(() => () => URL.revokeObjectURL(url), [url]);

  return (
    <Card className="p-5 sm:p-6">
      <h3 className="font-bold text-white/90">Where we measured</h3>
      <p className="mt-1 text-sm text-white/55">
        {METHOD_COPY[sampling.method]}
        {sampling.cast?.corrected && ` We also corrected a ${sampling.cast.tint} tint from your lighting.`}
      </p>
      <div className="mt-4 flex justify-center">
        <div className="relative inline-block">
          {/* eslint-disable-next-line @next/next/no-img-element -- local blob preview */}
          <img src={url} alt="Your selfie with the measured areas outlined" className="max-h-64 w-auto rounded-2xl" />
          {sampling.regions.map(([x0, y0, x1, y1], i) => (
            <span
              key={i}
              aria-hidden
              className="pointer-events-none absolute rounded-md ring-2 ring-white shadow-[0_0_0_3px_rgba(109,91,255,0.55)]"
              style={{
                left: `${x0 * 100}%`,
                top: `${y0 * 100}%`,
                width: `${(x1 - x0) * 100}%`,
                height: `${(y1 - y0) * 100}%`,
              }}
            />
          ))}
        </div>
      </div>
    </Card>
  );
}

export default function Results({
  result,
  photo,
  onRestart,
}: {
  result: AnalyseResult;
  photo: File | null;
  onRestart: () => void;
}) {
  const { profile, recommendations } = result;
  const top = recommendations[0];
  const confidencePct = Math.round(result.confidence * 100);
  // Same thresholds as the API's summary (LOW_CONFIDENCE, DISTANT_DELTA_E).
  const lowConfidence = result.confidence < 0.4 || top.delta_e > 7;
  const usesReference = recommendations.some((r) => sourceOf(r) === "reference");
  const usesApproximate = recommendations.some((r) => sourceOf(r) === "approximate");

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white/95">Your shade profile</h2>
          <p className="mt-1 text-white/60">{result.summary}</p>
        </div>
        <div className="flex items-center gap-4">
          <DeleteResultsButton sessionId={result.session_id} onDeleted={onRestart} />
          <GhostActionButton label="Try another photo" onClick={onRestart} />
        </div>
      </div>

      {lowConfidence && (
        <div role="status" className="rounded-2xl bg-rose-400/10 ring-1 ring-rose-300/30 px-4 py-3">
          <p className="font-semibold text-rose-100">Retake before you buy</p>
          <p className="mt-0.5 text-sm text-rose-100/80">
            We couldn&apos;t get a reliable reading from this photo, so treat these shades as a rough guide. Face a
            window in daylight, with no makeup or filters, and try again.
          </p>
          <div className="mt-3">
            <GhostActionButton label="Retake photo" onClick={onRestart} />
          </div>
        </div>
      )}

      {result.warnings.length > 0 && (
        <ul className="rounded-2xl bg-amber-400/10 ring-1 ring-amber-300/25 px-4 py-3 space-y-1">
          {result.warnings.map((w) => (
            <li key={w} className="text-sm text-amber-100/90">
              {w}
            </li>
          ))}
        </ul>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.15fr_1fr]">
        <div className="grid gap-6 content-start">
          <Card className="p-5 sm:p-6">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 items-center">
              <div className="col-span-2 flex items-center gap-3">
                <div className="flex -space-x-3">
                  <span
                    className="size-16 rounded-full ring-2 ring-[#0b0b0f]"
                    style={{ backgroundColor: result.skin.hex }}
                    title="Your measured skin colour"
                  />
                  <span
                    className="size-16 rounded-full ring-2 ring-[#0b0b0f]"
                    style={{ backgroundColor: top.hex }}
                    title={`Best match: ${top.shade_name}`}
                  />
                </div>
                <div className="text-xs text-white/50 leading-snug">
                  Your skin
                  <br />
                  vs best match
                </div>
              </div>
              <div>
                <div className="text-xs text-white/50">Depth</div>
                <div className="font-semibold text-white/90">{capitalise(profile.depth)}</div>
              </div>
              <div>
                <div className="text-xs text-white/50">Confidence</div>
                <div className={["font-semibold", lowConfidence ? "text-amber-200" : "text-white/90"].join(" ")}>
                  {confidencePct}%{lowConfidence && " · Low"}
                </div>
              </div>
            </div>
            <div className="mt-5 rounded-2xl bg-black/25 ring-1 ring-white/10 p-4">
              <div className="text-xs text-white/50">Undertone</div>
              <div className="text-lg font-bold text-white/90">{capitalise(profile.undertone)}</div>
              <div className="text-sm text-white/55">{UNDERTONE_COPY[profile.undertone]}</div>
            </div>
          </Card>

          <Card className="p-5 sm:p-6">
            <h3 className="font-bold text-white/90">Closest shades</h3>
            <ol className="mt-4 grid gap-2.5">
              {recommendations.map((s) => (
                <ShadeRow key={`${s.brand}-${s.product}-${s.shade_name}-${s.shade_code}`} shade={s} />
              ))}
            </ol>
            {usesApproximate && (
              <p className="mt-4 text-xs text-white/45 leading-relaxed">
                Brand shade colours come from retailer swatch photos collected in 2021 (
                <a
                  href="https://github.com/the-pudding/data/tree/master/foundation-names"
                  target="_blank"
                  rel="noreferrer"
                  className="underline underline-offset-2"
                >
                  The Pudding
                </a>
                ), so they&apos;re approximate and some shades may have changed since. Always swatch on your jawline
                in daylight before buying.
              </p>
            )}
            {usesReference && (
              <p className="mt-4 text-xs text-white/45 leading-relaxed">
                Reference shades show the exact colour to look for. Swatch the closest shades on your jawline in
                daylight.
              </p>
            )}
          </Card>

          {result.alternative && (
            <Card className="p-5 sm:p-6">
              <h3 className="font-bold text-white/90">Also worth a swatch</h3>
              <p className="mt-1 text-sm text-white/55">
                Your answers point to a {profile.undertone} undertone, but your photo leans{" "}
                {profile.image_undertone}. If {profile.undertone} shades look off on you, try this one side by side
                with your top match.
              </p>
              <ul className="mt-4">
                <ShadeRow shade={result.alternative} />
              </ul>
            </Card>
          )}

          {photo && result.sampling && <MeasuredRegions photo={photo} sampling={result.sampling} />}
        </div>

        <AssistantPanel result={result} />
      </div>
    </div>
  );
}
