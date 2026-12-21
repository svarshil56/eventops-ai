import { SAARTHI_NAME } from "@/lib/branding";
import { SaarthiLogo } from "@/components/ui/SaarthiLogo";

export function PageLoader({
  label = "Loading SAARTHI…",
  compact = false,
}: {
  label?: string;
  compact?: boolean;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={
        compact
          ? "flex items-center gap-3 py-8 text-sm text-[#D2D2D2]"
          : "flex min-h-screen flex-col items-center justify-center gap-4 bg-[var(--bg-canvas)] px-6 text-center"
      }
    >
      {compact ? (
        <span aria-hidden="true" className="h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-[#424242] border-t-[#FB3640] motion-reduce:animate-none" />
      ) : (
        <SaarthiLogo size={72} />
      )}
      <div>
        {!compact ? <p className="text-base font-semibold text-[#E3DAC9]">{SAARTHI_NAME}</p> : null}
        <p className={compact ? "text-[#D2D2D2]" : "mt-1 text-xs text-[#969696]"}>{label}</p>
      </div>
    </div>
  );
}
