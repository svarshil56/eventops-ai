export function LoadingIndicator() {
  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[#f6f4ef] px-4 py-2 text-xs text-[#5e5b55]"
      role="status"
      aria-live="polite"
    >
      <span className="h-2 w-2 animate-pulse rounded-full bg-[#c84b31]" />
      Thinking…
    </div>
  );
}
