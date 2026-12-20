import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-[#171614] text-[#f6f4ef] font-medium hover:bg-[#c84b31] active:scale-[0.98] disabled:opacity-50",
  secondary:
    "border border-[var(--border-strong)] bg-white text-[#171614] hover:bg-[#ebe7df] active:scale-[0.98] disabled:opacity-50",
  ghost: "text-[#5e5b55] hover:text-[#171614] hover:bg-black/[0.05] disabled:opacity-50",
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
