import type { ReactNode } from "react";

type BadgeTone = "neutral" | "info" | "success" | "warning" | "danger";

const TONES: Record<BadgeTone, string> = {
  neutral: "border-white/10 bg-white/[0.06] text-[#c8bdd4]",
  info: "border-[#d48374]/35 bg-[#d48374]/15 text-[#efb1a5]",
  success: "border-[#6ec4a7]/35 bg-[#6ec4a7]/15 text-[#98dec6]",
  warning: "border-[#e5b567]/35 bg-[#e5b567]/15 text-[#f2ce8d]",
  danger: "border-[#e26d7a]/35 bg-[#e26d7a]/15 text-[#f2a0a9]",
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
