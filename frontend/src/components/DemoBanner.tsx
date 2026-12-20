export function DemoBanner() {
  if (process.env.NEXT_PUBLIC_DEMO_MODE !== "true") {
    return null;
  }
  return (
    <div
      role="status"
      className="border-b border-[#d48374]/20 bg-[#1a1322] px-4 py-1.5 text-center text-[11px] font-medium tracking-wide text-[#e8b4a8]"
    >
      <span className="mr-2 inline-block h-1.5 w-1.5 rounded-full bg-[#d48374]" />
      DEMO STUDIO — Synthetic fixtures &amp; deterministic local providers (not live production
      database)
    </div>
  );
}
