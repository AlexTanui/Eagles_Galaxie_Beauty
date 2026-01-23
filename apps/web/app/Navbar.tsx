import Image from "next/image";
import PrimaryButton from "./PrimaryButton";

export default function Navbar() {
  return (
    <header className="w-full">
      <div className="mx-auto max-w-6xl px-6 py-6 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="size-14 rounded-xl overflow-hidden bg-white/60 ring-1 ring-black/5">
            <Image
              src="/eagle.png"
              alt="Eagle Galaxies"
              width={56}
              height={56}
              className="h-full w-full object-cover"
              priority
            />
          </div>

          <div className="font-semibold tracking-wide">EAGLE GALAXIES</div>
        </div>

        <div className="hidden md:block">
          <PrimaryButton href="/shade-match" label="Start Shade Match" />
        </div>

        <div className="md:hidden">
          <PrimaryButton href="/shade-match" label="Start" className="px-4 py-2.5" />
        </div>
      </div>
    </header>
  );
}
