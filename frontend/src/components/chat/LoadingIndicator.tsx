export function LoadingIndicator() {
  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[#000F08] px-4 py-2 text-xs text-[#D2D2D2]"
      role="status"
      aria-live="polite"
    >
      <span className="h-2 w-2 rounded-full bg-[#A6A6A6]" />
      Thinking…
    </div>
  );
}
