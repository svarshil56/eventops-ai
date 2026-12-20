export function DemoBanner() {
  if (process.env.NEXT_PUBLIC_DEMO_MODE !== "true") {
    return null;
  }
  return (
    <div
      role="status"
      className="border-b border-amber-700/60 bg-amber-950/70 px-4 py-2 text-center text-xs font-medium tracking-wide text-amber-200"
    >
      DEMO ENVIRONMENT — SYNTHETIC DATA & DETERMINISTIC DEMO PROVIDERS (NOT LIVE PRODUCTION
      DATABASE)
    </div>
  );
}
