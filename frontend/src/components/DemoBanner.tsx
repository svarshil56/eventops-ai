export function DemoBanner() {
  if (process.env.NEXT_PUBLIC_DEMO_MODE !== "true") {
    return null;
  }
  return (
    <div
      role="status"
      className="border-b border-[#b45309]/25 bg-[#fdf3e7] px-4 py-1.5 text-center text-[11px] font-medium tracking-wide text-[#92400e]"
    >
      DEMO ENVIRONMENT — Synthetic fixtures &amp; deterministic demo providers (not live production
      database)
    </div>
  );
}
