import type { ReactNode } from "react";

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-[var(--radius-card)] border border-white/[0.08] bg-[var(--bg-surface)] px-6 py-12 text-center">
      <h3 className="text-sm font-medium text-zinc-100">{title}</h3>
      <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-zinc-400">{description}</p>
      {action ? <div className="mt-5 flex justify-center">{action}</div> : null}
    </div>
  );
}
