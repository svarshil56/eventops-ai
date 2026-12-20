export function LoadingIndicator() {
  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[#0f0b14] px-4 py-2 text-xs text-[#b8adc5]"
      role="status"
      aria-live="polite"
    >
      <span className="h-2 w-2 animate-pulse rounded-full bg-[#d48374]" />
      Thinking…
    </div>
  );
}
