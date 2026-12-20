import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-[#d48374] text-[#0f0b14] font-semibold hover:bg-[#e09688] active:scale-[0.98] disabled:opacity-50 shadow-[0_0_20px_rgba(212,131,116,0.2)]",
  secondary:
    "border border-[var(--border-strong)] bg-[#1a1423] text-[#f4eff8] hover:bg-[#281f35] active:scale-[0.98] disabled:opacity-50",
  ghost: "text-[#b8adc5] hover:text-[#f4eff8] hover:bg-white/[0.07] disabled:opacity-50",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

export function Button({ variant = "secondary", className = "", ...props }: ButtonProps) {
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-1.5 rounded-[var(--radius-control)] px-3.5 py-2 text-xs transition duration-150 ${VARIANTS[variant]} ${className}`}
    />
  );
}
