import type { ServiceStatusItem } from "@/types/assistant";

interface SystemStatusPanelProps {
  services: ServiceStatusItem[];
}

export function SystemStatusPanel({ services }: SystemStatusPanelProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {services.map((svc) => (
        <div
          key={svc.name}
          className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1a1423] p-4 text-xs transition hover:border-[var(--border-strong)]"
        >
          <div className="flex items-center gap-2 font-medium text-[#f4eff8]">
            <span
              className={`h-2 w-2 rounded-full ${
                svc.operational
                  ? "bg-[#6ec4a7]"
                  : svc.configured
                    ? "bg-[#e5b567]"
                    : "bg-[#c8c3b8]"
              }`}
            />
            {svc.name}
          </div>
          <p className="mt-1 text-[#b8adc5]">{svc.detail}</p>
        </div>
      ))}
    </div>
  );
}
