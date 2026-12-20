import type { ReactNode } from "react";

type BadgeTone = "neutral" | "info" | "success" | "warning" | "danger";

const TONES: Record<BadgeTone, string> = {
  neutral: "border-black/10 bg-black/[0.04] text-[#5e5b55]",
  info: "border-[#c84b31]/25 bg-[#c84b31]/10 text-[#a53821]",
  success: "border-[#2d6a4f]/25 bg-[#2d6a4f]/10 text-[#1f513b]",
  warning: "border-[#b45309]/25 bg-[#b45309]/10 text-[#92400e]",
  danger: "border-[#9b2226]/25 bg-[#9b2226]/10 text-[#7f1d1d]",
};

export function Badge({ tone = "neutral", children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide ${TONES[tone]}`}
    >
      {children}
    </span>
  );
}
