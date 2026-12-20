"use client";

import { useEffect, useState } from "react";
import { IconSpark } from "@/components/ui/Icons";

/**
 * Editorial arrival curtain rendered immediately on initial SSR paint whenever a user
 * lands on or reloads an EventOps AI URL. Because RootLayout persists across client-side
 * navigations, it never replays when switching pages via the sidebar.
 */
export function LandingSplash() {
  const [phase, setPhase] = useState<"enter" | "exit" | "done">("enter");

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setPhase("done");
      return;
    }
    const exitTimer = setTimeout(() => setPhase("exit"), 1150);
    const doneTimer = setTimeout(() => setPhase("done"), 1650);
    return () => {
      clearTimeout(exitTimer);
      clearTimeout(doneTimer);
    };
  }, []);

  if (phase === "done") {
    return null;
  }

  return (
    <div
      role="dialog"
      aria-label="EventOps AI loading"
      onClick={() => setPhase("exit")}
      className={`fixed inset-0 z-[100] flex cursor-pointer flex-col items-center justify-center bg-[#0f0b14] transition-all duration-500 ease-out ${
        phase === "exit" ? "pointer-events-none -translate-y-3 opacity-0" : "opacity-100"
      }`}
    >
      {/* Ambient rose-copper & plum spotlight */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(45% 40% at 50% 45%, rgba(212, 131, 116, 0.18) 0%, rgba(112, 74, 150, 0.12) 40%, transparent 72%)",
        }}
      />

      <div className="relative flex flex-col items-center gap-5 px-6 text-center">
        <div className="relative flex h-12 w-12 items-center justify-center rounded-xl border border-[#d48374]/40 bg-[#1a1423] shadow-[0_0_36px_rgba(212,131,116,0.28)]">
          <div className="animate-pulse-ring absolute inset-0 rounded-xl border border-[#d48374]/35" />
          <IconSpark className="h-5 w-5 text-[#e09688]" />
        </div>

        <div className="animate-splash-word space-y-1.5">
          <h1 className="font-display text-5xl tracking-tight text-[#f4eff8] sm:text-6xl">
            EventOps<span className="text-[#d48374]">.</span>
          </h1>
          <p className="text-[11px] font-medium uppercase tracking-[0.28em] text-[#b8adc5]">
            i.Fest Intelligence Studio
          </p>
        </div>

        {/* Hairline loading sweep */}
        <div className="h-[1.5px] w-40 overflow-hidden rounded-full bg-white/[0.08]">
          <div className="animate-splash-line h-full w-full bg-gradient-to-r from-[#d48374] via-[#f0b4a8] to-[#d48374]" />
        </div>
      </div>

      <span className="absolute bottom-8 text-[10px] uppercase tracking-[0.2em] text-[#827592]">
        Click anywhere to enter
      </span>
    </div>
  );
}
