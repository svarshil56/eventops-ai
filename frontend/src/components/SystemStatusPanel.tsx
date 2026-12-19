import type { ServiceStatusItem } from "@/types/assistant";

interface SystemStatusPanelProps {
  services: ServiceStatusItem[];
}

export function SystemStatusPanel({ services }: SystemStatusPanelProps) {
  return (
    <div className="mt-3 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-5">
      {services.map((svc) => (
        <div
          key={svc.name}
          className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs"
        >
          <div className="flex items-center gap-2 font-medium text-slate-200">
            <span
              className={`h-2 w-2 rounded-full ${
                svc.operational
                  ? "bg-emerald-400"
                  : svc.configured
                    ? "bg-amber-400"
                    : "bg-slate-600"
              }`}
            />
            {svc.name}
          </div>
          <p className="mt-1 text-slate-400">{svc.detail}</p>
        </div>
      ))}
    </div>
  );
}
