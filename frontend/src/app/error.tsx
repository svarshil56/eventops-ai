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
      <h2 className="font-display text-3xl text-[#E3DAC9]">Something went wrong</h2>
      <p className="mt-2 text-sm text-[#D2D2D2]">
        {error.message || "An unexpected interface error occurred."}
      </p>
      <button
        type="button"
        onClick={reset}
        className="mt-5 rounded-[var(--radius-control)] bg-[#FB3640] px-4 py-2 text-sm font-semibold text-[#000F08] hover:bg-[#E52C36]"
      >
        Try again
      </button>
    </div>
  );
}
