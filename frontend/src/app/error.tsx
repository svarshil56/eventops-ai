"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-xl px-6 py-20 text-center">
      <h2 className="font-display text-3xl text-[#f4eff8]">Something went wrong</h2>
      <p className="mt-2 text-sm text-[#b8adc5]">
        {error.message || "An unexpected interface error occurred."}
      </p>
      <button
        type="button"
        onClick={reset}
        className="mt-5 rounded-[var(--radius-control)] bg-[#f4eff8] px-4 py-2 text-sm font-medium text-[#0f0b14] hover:bg-[#d48374]"
      >
        Try again
      </button>
    </div>
  );
}
