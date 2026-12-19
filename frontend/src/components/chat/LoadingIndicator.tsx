export function LoadingIndicator() {
  return (
    <div
      className="inline-flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-4 py-3 text-sm text-slate-300"
      role="status"
      aria-live="polite"
    >
      <span className="h-2 w-2 animate-pulse rounded-full bg-sky-400" />
      Searching indexed documents…
    </div>
  );
}
