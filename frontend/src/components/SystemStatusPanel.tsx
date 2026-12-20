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
          className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-4 text-xs transition hover:border-[var(--border-strong)]"
        >
          <div className="flex items-center gap-2 font-medium text-[#171614]">
            <span
              className={`h-2 w-2 rounded-full ${
                svc.operational
                  ? "bg-[#2d6a4f]"
                  : svc.configured
                    ? "bg-[#b45309]"
                    : "bg-[#c8c3b8]"
              }`}
            />
            {svc.name}
          </div>
          <p className="mt-1 text-[#5e5b55]">{svc.detail}</p>
        </div>
      ))}
    </div>
  );
}
