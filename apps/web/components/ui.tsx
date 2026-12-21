import Image from "next/image";
import Link from "next/link";

const primaryClasses = [
  "group relative inline-flex items-center justify-center gap-3",
  "rounded-full px-7 py-3.5 sm:px-9 sm:py-4",
  "font-semibold text-sm sm:text-base",
  "text-white no-underline",
  "transition-all duration-200",
  "active:scale-[0.99]",
  "focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-white/15",
  "ring-1 ring-white/15",
  "shadow-[0_18px_70px_rgba(109,91,255,0.30)] hover:shadow-[0_28px_110px_rgba(109,91,255,0.42)]",
  "disabled:opacity-50 disabled:pointer-events-none",
].join(" ");

const primaryStyle = {
  background:
    "linear-gradient(180deg, rgba(155,142,255,1) 0%, rgba(109,91,255,1) 55%, rgba(92,76,255,1) 100%)",
};

function PrimaryInner({ label, arrow }: { label: string; arrow: boolean }) {
  return (
    <>
      <span
        className="pointer-events-none absolute inset-0 rounded-full"
        style={{
          boxShadow: "inset 0 1px 0 rgba(255,255,255,0.38), inset 0 -16px 34px rgba(0,0,0,0.25)",
        }}
      />
      <span
        className="pointer-events-none absolute -inset-3 rounded-full opacity-60 blur-2xl"
        style={{ background: "radial-gradient(circle at 50% 50%, rgba(109,91,255,0.55), transparent 62%)" }}
      />
      <span className="pointer-events-none absolute inset-0 rounded-full overflow-hidden">
        <span className="absolute -left-1/2 top-0 h-full w-1/2 bg-white/20 blur-xl rotate-12 translate-x-0 opacity-0 group-hover:translate-x-[230%] group-hover:opacity-100 transition-all duration-700" />
      </span>
      <span className="relative">{label}</span>
      {arrow && (
        <span
          aria-hidden
          className="relative grid place-items-center size-9 sm:size-10 rounded-full bg-white/95 text-black ring-1 ring-black/10 shadow-[0_10px_30px_rgba(0,0,0,0.30)] transition-transform duration-200 group-hover:translate-x-0.5"
        >
          →
        </span>
      )}
    </>
  );
}

export function PrimaryButton({
  href,
  label,
  className = "",
  arrow = true,
}: {
  href: string;
  label: string;
  className?: string;
  arrow?: boolean;
}) {
  return (
    <Link href={href} className={`${primaryClasses} ${className}`} style={primaryStyle}>
      <PrimaryInner label={label} arrow={arrow} />
    </Link>
  );
}

export function PrimaryActionButton({
  label,
  onClick,
  disabled,
  type = "button",
  className = "",
  arrow = true,
}: {
  label: string;
  onClick?: () => void;
  disabled?: boolean;
  type?: "button" | "submit";
  className?: string;
  arrow?: boolean;
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${primaryClasses} ${className}`}
      style={primaryStyle}
    >
      <PrimaryInner label={label} arrow={arrow} />
    </button>
  );
}

const ghostClasses = [
  "inline-flex items-center justify-center",
  "rounded-full px-6 py-3.5 sm:px-8",
  "text-sm sm:text-base font-medium",
  "text-white/85 no-underline",
  "bg-white/[0.06] hover:bg-white/[0.10]",
  "ring-1 ring-white/12 hover:ring-white/20",
  "shadow-[0_18px_60px_rgba(0,0,0,0.35)]",
  "transition disabled:opacity-50",
].join(" ");

export function GhostButton({ href, label }: { href: string; label: string }) {
  return (
    <Link href={href} className={ghostClasses}>
      {label}
    </Link>
  );
}

export function GhostActionButton({
  label,
  onClick,
  disabled,
}: {
  label: string;
  onClick?: () => void;
  disabled?: boolean;
}) {
  return (
    <button type="button" onClick={onClick} disabled={disabled} className={ghostClasses}>
      {label}
    </button>
  );
}

export function Pill({ children }: { children: React.ReactNode }) {
  return (
    <span className="rounded-full bg-white/[0.06] ring-1 ring-white/10 px-4 py-2 text-xs sm:text-sm text-white/70">
      {children}
    </span>
  );
}

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div
      className={[
        "rounded-3xl bg-white/[0.06] backdrop-blur-xl",
        "ring-1 ring-white/10",
        "shadow-[0_22px_90px_rgba(0,0,0,0.45)]",
        className,
      ].join(" ")}
    >
      {children}
    </div>
  );
}

export function Background() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10">
      <div className="absolute inset-0 bg-[#0b0b0f]" />
      <div className="absolute -top-48 left-1/2 h-[520px] w-[860px] -translate-x-1/2 rounded-full bg-white/[0.06] blur-3xl" />
      <div className="absolute -bottom-56 left-1/2 h-[520px] w-[860px] -translate-x-1/2 rounded-full bg-white/[0.05] blur-3xl" />
      <div className="absolute inset-0 bg-gradient-to-b from-black/20 via-transparent to-black/45" />
    </div>
  );
}

export function SiteHeader({ cta = true }: { cta?: boolean }) {
  return (
    <header className="sticky top-0 z-50">
      <div className="bg-[#0b0b0f]/70 backdrop-blur-xl border-b border-white/10">
        <div className="mx-auto max-w-6xl px-6 py-4 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3">
            <Image src="/eagleLogo.png" alt="" width={44} height={44} priority className="size-10 sm:size-11" />
            <div className="leading-tight">
              <div className="text-sm sm:text-base font-semibold tracking-wide text-white/90">EAGLE GALAXIES</div>
              <div className="text-xs text-white/50">AI shade intelligence</div>
            </div>
          </Link>
          {cta && (
            <>
              <div className="hidden sm:block">
                <PrimaryButton href="/shade-match" label="Start Shade Match" />
              </div>
              <div className="sm:hidden">
                <PrimaryButton href="/shade-match" label="Start" className="px-5 py-2.5" arrow={false} />
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
