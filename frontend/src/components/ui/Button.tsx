import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-sky-500 text-zinc-950 font-medium hover:bg-sky-400 active:scale-[0.98] disabled:opacity-50",
  secondary:
    "border border-white/10 bg-white/[0.04] text-zinc-200 hover:bg-white/[0.08] hover:border-white/20 active:scale-[0.98] disabled:opacity-50",
  ghost: "text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.05] disabled:opacity-50",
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
