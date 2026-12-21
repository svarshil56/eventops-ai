import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-6 text-center text-[var(--text-primary)]">
      <p className="text-xs font-medium uppercase tracking-[0.22em] text-[#FB3640]">404</p>
      <h1 className="font-display mt-3 text-5xl tracking-tight text-[#E3DAC9] sm:text-6xl">
        Page not found.
      </h1>
      <p className="mt-3 max-w-md text-sm text-[#D2D2D2]">
        The workspace route you requested does not exist or may have moved.
      </p>
      <Link
        href="/"
        className="mt-6 rounded-[var(--radius-control)] bg-[#FB3640] px-5 py-2.5 text-xs font-semibold text-[#000F08] shadow-sm transition hover:bg-[#E52C36]"
      >
        Return to Command Centre
      </Link>
    </main>
  );
}
