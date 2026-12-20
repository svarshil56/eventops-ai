import { IconSpark } from "@/components/ui/Icons";

export function SkeletonBlock({ className = "" }: { className?: string }) {
  return <div className={`skeleton-shimmer rounded-lg ${className}`} aria-hidden="true" />;
}

export function BrandedLoader({ label = "Loading workspace…" }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-[55vh] flex-col items-center justify-center gap-4 px-6 text-center"
    >
      <div className="relative flex h-12 w-12 items-center justify-center rounded-xl border border-[#d48374]/35 bg-[#1a1423] shadow-[0_0_28px_rgba(212,131,116,0.22)]">
        <div className="animate-pulse-ring absolute inset-0 rounded-xl border border-[#d48374]/40" />
        <IconSpark className="h-5 w-5 text-[#e09688]" />
      </div>
      <div className="space-y-1">
        <div className="text-sm font-medium text-[#f4eff8]">
          EventOps<span className="text-[#d48374]">.</span>
        </div>
        <p className="text-xs text-[#827592]">{label}</p>
      </div>
    </div>
  );
}

export function DashboardSkeleton() {
  return (
    <div role="status" aria-label="Loading page content" className="mx-auto w-full max-w-6xl space-y-8 px-6 py-8">
      <div className="space-y-3 border-b border-[var(--border-subtle)] pb-8">
        <SkeletonBlock className="h-5 w-36 rounded-full" />
        <SkeletonBlock className="h-12 w-2/3 max-w-xl" />
        <SkeletonBlock className="h-4 w-1/2 max-w-md" />
      </div>
      <div className="grid grid-cols-2 gap-6 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="space-y-2.5 rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1a1423] p-5">
            <SkeletonBlock className="h-3 w-20" />
            <SkeletonBlock className="h-9 w-24" />
            <SkeletonBlock className="h-3 w-28" />
          </div>
        ))}
      </div>
      <div className="space-y-3 rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1a1423] p-6">
        <SkeletonBlock className="h-5 w-44" />
        <SkeletonBlock className="h-4 w-full" />
        <SkeletonBlock className="h-4 w-5/6" />
        <SkeletonBlock className="h-4 w-2/3" />
      </div>
    </div>
  );
}
