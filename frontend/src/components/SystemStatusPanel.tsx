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
          className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-4 text-xs shadow-[0_1px_2px_rgba(0,15,8,0.12)] transition hover:-translate-y-0.5 hover:border-[var(--border-strong)] hover:shadow-[0_8px_22px_rgba(0,15,8,0.2)]"
        >
          <div className="flex items-center gap-2 font-medium text-[#E3DAC9]">
            <span
              className={`h-2 w-2 rounded-full ${
                svc.operational
                  ? "bg-[#A6A6A6]"
                  : svc.configured
                    ? "bg-[#D2D2D2]"
                    : "bg-[#969696]"
              }`}
            />
            <span>{svc.name}</span>
            <span className="ml-auto rounded-full bg-[#252525] px-2 py-0.5 text-[9px] font-semibold uppercase tracking-wider text-[#D2D2D2]">
              {svc.operational ? "Ready" : svc.configured ? "Setup" : "Offline"}
            </span>
          </div>
          <p className="mt-1 text-[#D2D2D2]">{svc.detail}</p>
        </div>
      ))}
    </div>
  );
}
