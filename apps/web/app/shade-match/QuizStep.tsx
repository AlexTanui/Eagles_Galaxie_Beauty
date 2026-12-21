"use client";

import { GhostActionButton, PrimaryActionButton } from "@/components/ui";
import type { Questionnaire } from "@/lib/api";

type Question<K extends keyof Questionnaire> = {
  key: K;
  title: string;
  hint: string;
  options: { value: NonNullable<Questionnaire[K]>; label: string }[];
};

const QUESTIONS: [
  Question<"vein_colour">,
  Question<"jewellery">,
  Question<"sun_reaction">,
  Question<"skin_looks_greyish">,
] = [
  {
    key: "vein_colour",
    title: "What colour are the veins on your inner wrist?",
    hint: "Look in daylight.",
    options: [
      { value: "blue", label: "Blue" },
      { value: "purple", label: "Purple" },
      { value: "green", label: "Green" },
      { value: "mixed", label: "A mix / hard to tell" },
    ],
  },
  {
    key: "jewellery",
    title: "Which jewellery flatters you more?",
    hint: "Think about which one makes your skin look brighter.",
    options: [
      { value: "silver", label: "Silver" },
      { value: "gold", label: "Gold" },
      { value: "both", label: "Both equally" },
    ],
  },
  {
    key: "sun_reaction",
    title: "How does your skin react to the sun?",
    hint: "Without sunscreen, after about 30 minutes.",
    options: [
      { value: "burns", label: "Burns easily" },
      { value: "burns_then_tans", label: "Burns, then tans" },
      { value: "tans", label: "Tans easily" },
      { value: "rarely_burns", label: "Rarely burns" },
    ],
  },
  {
    key: "skin_looks_greyish",
    title: "Do most foundations look a little grey or ashy on you?",
    hint: "Common with olive undertones.",
    options: [
      { value: "yes", label: "Yes, often" },
      { value: "no", label: "No" },
    ],
  },
];

function Chip({ selected, label, onClick }: { selected: boolean; label: string; onClick: () => void }) {
  return (
    <button
      type="button"
      aria-pressed={selected}
      onClick={onClick}
      className={[
        "rounded-full px-4 py-2.5 text-sm transition ring-1",
        selected
          ? "bg-[#6d5bff] text-white ring-[#9b8eff] shadow-[0_10px_30px_rgba(109,91,255,0.35)]"
          : "bg-white/[0.06] text-white/75 ring-white/10 hover:bg-white/[0.10]",
      ].join(" ")}
    >
      {label}
    </button>
  );
}

export default function QuizStep({
  quiz,
  onChange,
  onBack,
  onSubmit,
  submitting,
  error,
}: {
  quiz: Questionnaire;
  onChange: (q: Questionnaire) => void;
  onBack: () => void;
  onSubmit: () => void;
  submitting: boolean;
  error: string | null;
}) {
  function set<K extends keyof Questionnaire>(key: K, value: Questionnaire[K]) {
    onChange({ ...quiz, [key]: quiz[key] === value ? undefined : value });
  }

  return (
    <div>
      <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white/95">A few quick questions</h2>
      <p className="mt-2 text-white/60">
        These help confirm your undertone, which a camera can misread. Skip any you&apos;re not sure about.
      </p>

      <div className="mt-8 grid gap-6">
        {QUESTIONS.map((q) => (
          <fieldset key={q.key}>
            <legend className="font-semibold text-white/90">{q.title}</legend>
            <p className="text-sm text-white/50 mt-1">{q.hint}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {q.options.map((o) => (
                <Chip
                  key={o.value}
                  label={o.label}
                  selected={quiz[q.key] === o.value}
                  onClick={() => set(q.key, o.value as never)}
                />
              ))}
            </div>
          </fieldset>
        ))}
      </div>

      {error && (
        <p role="alert" className="mt-6 rounded-2xl bg-rose-500/10 ring-1 ring-rose-400/30 px-4 py-3 text-sm text-rose-200">
          {error}
        </p>
      )}

      <div className="mt-9 flex flex-wrap gap-3">
        <PrimaryActionButton
          label={submitting ? "Analysing your skin…" : "Find my shade"}
          onClick={onSubmit}
          disabled={submitting}
        />
        <GhostActionButton label="Back" onClick={onBack} disabled={submitting} />
      </div>
    </div>
  );
}
