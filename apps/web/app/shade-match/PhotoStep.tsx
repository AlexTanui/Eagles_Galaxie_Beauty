"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { GhostActionButton, PrimaryActionButton } from "@/components/ui";

export type Point = { x: number; y: number };

const TIPS = [
  "Face a window in daylight. Avoid lamps, flash and direct sun.",
  "Bare skin is best: no foundation, filters or beauty mode.",
  "Fill most of the frame with your face.",
];

export default function PhotoStep({
  photo,
  point,
  onPhoto,
  onPoint,
  onNext,
}: {
  photo: File | null;
  point: Point | null;
  onPhoto: (file: File | null) => void;
  onPoint: (p: Point | null) => void;
  onNext: () => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const previewUrl = useMemo(() => (photo ? URL.createObjectURL(photo) : null), [photo]);
  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function handleFile(file: File | undefined) {
    setError(null);
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("That file isn't a photo. Please choose a JPG or PNG.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("That photo is over 10 MB. Please choose a smaller one.");
      return;
    }
    onPoint(null);
    onPhoto(file);
  }

  function handleTap(e: React.MouseEvent<HTMLImageElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    onPoint({
      x: Math.min(Math.max((e.clientX - rect.left) / rect.width, 0), 1),
      y: Math.min(Math.max((e.clientY - rect.top) / rect.height, 0), 1),
    });
  }

  return (
    <div className="grid gap-8 md:grid-cols-[1fr_1.1fr] items-start">
      <div>
        <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white/95">Add a selfie</h2>
        <p className="mt-2 text-white/60 leading-relaxed">
          We find your face and measure the colour of both cheeks. Good light is the biggest factor in an accurate
          match.
        </p>
        <ul className="mt-5 space-y-2.5">
          {TIPS.map((t) => (
            <li key={t} className="flex gap-3 text-sm text-white/70">
              <span aria-hidden className="mt-1.5 size-1.5 shrink-0 rounded-full bg-[#9b8eff]" />
              {t}
            </li>
          ))}
        </ul>
        <p className="mt-5 text-xs text-white/45 leading-relaxed">
          Your photo is only used to measure your skin colour. It is not stored, and it is never sent to the AI
          assistant.
        </p>

        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          capture="user"
          className="sr-only"
          onChange={(e) => {
            handleFile(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <div className="mt-7 flex flex-wrap gap-3">
          {photo ? (
            <>
              <PrimaryActionButton label="Continue" onClick={onNext} />
              <GhostActionButton label="Change photo" onClick={() => inputRef.current?.click()} />
            </>
          ) : (
            <PrimaryActionButton label="Take or upload photo" onClick={() => inputRef.current?.click()} />
          )}
        </div>
        {error && (
          <p role="alert" className="mt-4 text-sm text-rose-300">
            {error}
          </p>
        )}
      </div>

      <div
        className="rounded-3xl bg-black/30 ring-1 ring-white/10 p-3 min-h-[280px] grid place-items-center"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFile(e.dataTransfer.files?.[0]);
        }}
      >
        {previewUrl ? (
          <div className="w-full">
            <div className="relative mx-auto w-fit">
              {/* eslint-disable-next-line @next/next/no-img-element -- local blob preview */}
              <img
                src={previewUrl}
                alt="Your selfie. Optionally tap your cheek to choose where we sample."
                onClick={handleTap}
                className="block max-h-[460px] w-auto max-w-full rounded-2xl cursor-crosshair select-none"
                draggable={false}
              />
              {point && (
                <span
                  aria-hidden
                  className="pointer-events-none absolute size-9 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-white shadow-[0_0_0_4px_rgba(109,91,255,0.6)]"
                  style={{ left: `${point.x * 100}%`, top: `${point.y * 100}%` }}
                />
              )}
            </div>
            <p className="mt-3 text-center text-sm text-white/60">
              {point ? (
                <>
                  Sampling here. Tap again to move it, or{" "}
                  <button type="button" onClick={() => onPoint(null)} className="underline underline-offset-4">
                    find my cheeks automatically
                  </button>
                  .
                </>
              ) : (
                "We'll find your cheeks automatically. To choose the spot yourself, tap your cheek or jawline."
              )}
            </p>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="text-center text-white/50 text-sm px-6 py-16"
          >
            <span aria-hidden className="block text-4xl mb-3">◎</span>
            Drop a photo here, or tap to choose one
          </button>
        )}
      </div>
    </div>
  );
}
