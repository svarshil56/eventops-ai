export function DemoBanner() {
  if (process.env.NEXT_PUBLIC_DEMO_MODE !== "true") {
    return null;
  }
  return (
    <div
      role="status"
      className="border-b border-[#FB3640]/20 bg-[#1B1B1B] px-4 py-2 text-center text-[11px] font-medium tracking-wide text-[#D2D2D2]"
    >
      <span className="mr-2 inline-block h-1.5 w-1.5 rounded-full bg-[#FB3640]" />
      DEMO STUDIO — Synthetic fixtures &amp; deterministic local providers (not live production
      database)
    </div>
  );
}
