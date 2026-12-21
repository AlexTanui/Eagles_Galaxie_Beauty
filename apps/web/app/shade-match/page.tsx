"use client";

import { useState } from "react";
import { Background, Card, SiteHeader } from "@/components/ui";
import { analysePhoto, type AnalyseResult, type Questionnaire } from "@/lib/api";
import PhotoStep, { type Point } from "./PhotoStep";
import QuizStep from "./QuizStep";
import Results from "./Results";

type Step = "photo" | "quiz" | "results";
const STEPS: { id: Step; label: string }[] = [
  { id: "photo", label: "Photo" },
  { id: "quiz", label: "Questions" },
  { id: "results", label: "Your match" },
];

export default function ShadeMatchPage() {
  const [step, setStep] = useState<Step>("photo");
  const [photo, setPhoto] = useState<File | null>(null);
  const [point, setPoint] = useState<Point | null>(null);
  const [quiz, setQuiz] = useState<Questionnaire>({});
  const [result, setResult] = useState<AnalyseResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (!photo) {
      setStep("photo");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      setResult(await analysePhoto(photo, quiz, point));
      setStep("results");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  function restart() {
    setPhoto(null);
    setPoint(null);
    setResult(null);
    setError(null);
    setStep("photo");
  }

  const currentIndex = STEPS.findIndex((s) => s.id === step);

  return (
    <main className="min-h-screen text-white">
      <Background />
      <SiteHeader cta={false} />

      <section className="mx-auto max-w-6xl px-6 py-10 sm:py-14">
        <ol className="flex items-center gap-2 sm:gap-3 text-xs sm:text-sm" aria-label="Progress">
          {STEPS.map((s, i) => (
            <li key={s.id} className="flex items-center gap-2 sm:gap-3">
              <span
                aria-current={i === currentIndex ? "step" : undefined}
                className={[
                  "rounded-full px-3 py-1.5 ring-1",
                  i === currentIndex
                    ? "bg-white text-black ring-white"
                    : i < currentIndex
                      ? "bg-white/[0.10] text-white/80 ring-white/15"
                      : "text-white/40 ring-white/10",
                ].join(" ")}
              >
                {i + 1}. {s.label}
              </span>
              {i < STEPS.length - 1 && <span aria-hidden className="h-px w-4 sm:w-8 bg-white/15" />}
            </li>
          ))}
        </ol>

        <div className="mt-8">
          {step === "results" && result ? (
            <Results result={result} photo={photo} onRestart={restart} />
          ) : (
            <Card className="p-6 sm:p-10">
              {step === "photo" && (
                <PhotoStep
                  photo={photo}
                  point={point}
                  onPhoto={setPhoto}
                  onPoint={setPoint}
                  onNext={() => setStep("quiz")}
                />
              )}
              {step === "quiz" && (
                <QuizStep
                  quiz={quiz}
                  onChange={setQuiz}
                  onBack={() => setStep("photo")}
                  onSubmit={submit}
                  submitting={submitting}
                  error={error}
                />
              )}
            </Card>
          )}
        </div>
      </section>
    </main>
  );
}
