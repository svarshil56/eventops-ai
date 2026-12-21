import type { ReactNode } from "react";

type BadgeTone = "neutral" | "info" | "success" | "warning" | "danger";

const TONES: Record<BadgeTone, string> = {
  neutral: "border-[#303030] bg-[#252525] text-[#D2D2D2]",
  info: "border-[#A6A6A6]/30 bg-[#A6A6A6]/10 text-[#C4C4C4]",
  success: "border-[#A6A6A6]/35 bg-[#A6A6A6]/15 text-[#C4C4C4]",
  warning: "border-[#D2D2D2]/35 bg-[#D2D2D2]/15 text-[#D2D2D2]",
  danger: "border-[#FB3640]/35 bg-[#FB3640]/15 text-[#FB3640]",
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
