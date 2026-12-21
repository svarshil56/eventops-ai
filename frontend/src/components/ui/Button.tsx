import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-[#FB3640] text-[#0A0A0A] font-semibold hover:bg-[#E52C36] active:scale-[0.98] disabled:opacity-50 shadow-sm",
  secondary:
    "border border-[var(--border-strong)] bg-[#1B1B1B] text-[#E3DAC9] hover:bg-[#292929] active:scale-[0.98] disabled:opacity-50",
  ghost: "text-[#D2D2D2] hover:text-[#E3DAC9] hover:bg-[#252525] disabled:opacity-50",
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
