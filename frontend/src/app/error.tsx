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
      <h2 className="font-display text-3xl text-[#171614]">Something went wrong</h2>
      <p className="mt-2 text-sm text-[#5e5b55]">
        {error.message || "An unexpected interface error occurred."}
      </p>
      <button
        type="button"
        onClick={reset}
        className="mt-5 rounded-[var(--radius-control)] bg-[#171614] px-4 py-2 text-sm font-medium text-[#f6f4ef] hover:bg-[#c84b31]"
      >
        Try again
      </button>
    </div>
  );
}
