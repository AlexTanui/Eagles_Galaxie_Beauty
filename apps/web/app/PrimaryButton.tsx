import Link from "next/link";

type Props = {
  href: string;
  label: string;
  className?: string;
};

export default function PrimaryButton({ href, label, className = "" }: Props) {
  return (
    <Link
      href={href}
      className={[
        "group inline-flex items-center gap-3 rounded-full",
        "bg-[#6D5BFF] text-white",
        "px-6 py-3 md:px-7 md:py-3.5",
        "shadow-[0_18px_40px_rgba(109,91,255,0.35)]",
        "hover:shadow-[0_22px_55px_rgba(109,91,255,0.45)]",
        "transition",
        className,
      ].join(" ")}
    >
      <span className="text-sm md:text-base font-medium">{label}</span>

      <span className="grid place-items-center size-8 rounded-full bg-white text-black">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
          <path
            d="M9 18l6-6-6-6"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
    </Link>
  );
}
