import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { fetchSystemStatus } from "@/services/assistant";
import { fetchAlertsHealth, fetchBackendHealth, fetchRagHealth } from "@/services/health";

export default async function HomePage() {
  const [health, systemStatus, alertsHealth, ragHealth] = await Promise.all([
    fetchBackendHealth(),
    fetchSystemStatus(),
    fetchAlertsHealth(),
    fetchRagHealth(),
  ]);

  const activeAlertsDisplay =
    alertsHealth && alertsHealth.database_configured
      ? String(alertsHealth.active_alert_count)
      : "—";

  const warningThresholdDisplay = alertsHealth ? `${alertsHealth.warning_threshold}%` : "—";
  const ragReadyDisplay = ragHealth ? (ragHealth.ready ? "Ready" : "Pending") : "Offline";

  return (
    <AppShell
      title="Command Centre"
      subtitle="i.Fest operations intelligence backed by EventOps AI endpoints"
      actions={
        <Link
          href="/chat"
          className="rounded-[var(--radius-control)] bg-[#FB3640] px-3.5 py-2 text-xs font-semibold text-[#000F08] shadow-sm transition hover:bg-[#E52C36] active:scale-[0.98]"
        >
          Ask AI Assistant
        </Link>
      }
    >
      <div className="space-y-8">
        <section className="overflow-hidden rounded-[26px] border border-[#303030] bg-[#141414] px-6 py-8 text-[#E3DAC9] sm:px-9 sm:py-10">
          <div className="flex flex-col justify-between gap-8 lg:flex-row lg:items-end">
            <div className="max-w-2xl space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.07] px-3 py-1.5 text-[11px] font-medium tracking-wide text-white/90">
                <span
                  className={`h-2 w-2 rounded-full ${
                    health ? "bg-[#A6A6A6]" : "bg-[#D2D2D2]"
                  }`}
                />
                {health ? `API online · ${health.environment}` : "API unreachable"}
              </div>
              <h2 className="font-display text-[2.8rem] leading-[0.98] tracking-tight text-[#E3DAC9] sm:text-6xl">
                The event floor, <span className="italic text-[#D2D2D2]">in focus.</span>
              </h2>
              <p className="max-w-xl text-sm leading-relaxed text-[#D2D2D2]">
                Rulebooks, registration signals, and capacity alerts in one clear view of i.Fest.
              </p>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <Link
                href="/intelligence"
                className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-4 py-2.5 text-xs font-medium text-[#D2D2D2] transition-colors hover:bg-[#252525] hover:text-[#E3DAC9]"
              >
                Live Intelligence <span aria-hidden="true" className="ml-1">↗</span>
              </Link>
              <Link
                href="/alerts"
                className="rounded-[var(--radius-control)] bg-[#FB3640] px-4 py-2.5 text-xs font-semibold text-[#000F08] transition hover:bg-[#E52C36]"
              >
                View alerts <span className="ml-1 tabular-nums">{activeAlertsDisplay}</span>
              </Link>
            </div>
          </div>
        </section>

        {/* Operational metrics */}
        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:p-5">
            <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#969696]">
              Backend API
            </div>
            <div className="font-display tabular-nums mt-3 text-3xl text-[#E3DAC9] sm:text-4xl">
              {health ? "Online" : "Offline"}
            </div>
            <div className="mt-1.5 text-[11px] text-[#D2D2D2]">
              {health ? `v${health.version}` : "Port 8000 unreachable"}
            </div>
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:p-5">
            <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#969696]">
              Active Alerts
            </div>
            <div className="font-display tabular-nums mt-3 text-3xl text-[#FB3640] sm:text-4xl">
              {activeAlertsDisplay}
            </div>
            <div className="mt-1.5 text-[11px] text-[#D2D2D2]">
              {alertsHealth?.database_configured
                ? alertsHealth.status
                : "Database unavailable"}
            </div>
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:p-5">
            <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#969696]">
              Warning Threshold
            </div>
            <div className="font-display tabular-nums mt-3 text-3xl text-[#E3DAC9] sm:text-4xl">
              {warningThresholdDisplay}
            </div>
            <div className="mt-1.5 text-[11px] text-[#D2D2D2]">
              {alertsHealth ? `Every ${alertsHealth.monitor_interval_minutes} min` : "Unavailable"}
            </div>
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:p-5">
            <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#969696]">
              RAG Pipeline
            </div>
            <div className="font-display tabular-nums mt-3 text-3xl text-[#E3DAC9] sm:text-4xl">
              {ragReadyDisplay}
            </div>
            <div className="mt-1.5 truncate text-[11px] text-[#D2D2D2]">
              {ragHealth ? ragHealth.namespace : "Unavailable"}
            </div>
          </div>
        </section>

        {/* System Status & Workspace Index */}
        <section className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-[#E3DAC9]">Integration Readiness</h3>
              <Link href="/status" className="text-xs text-[#969696] transition-colors hover:text-[#E3DAC9]">
                Inspect all →
              </Link>
            </div>
            {systemStatus ? (
              <SystemStatusPanel services={systemStatus.services} />
            ) : (
              <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5 text-xs text-[#D2D2D2]">
                Backend API unreachable. Verify FastAPI is running on port 8000 to inspect live
                service status.
              </div>
            )}
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-medium text-[#E3DAC9]">Workspaces</h3>
            <div className="divide-y divide-[var(--border-subtle)] overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B]">
              {[
                {
                  href: "/chat",
                  name: "AI Assistant",
                  desc: "Unified RAG, live SQL, and capacity answers.",
                },
                {
                  href: "/knowledge",
                  name: "Knowledge Base",
                  desc: "Drag-and-drop uploads and chunk search.",
                },
                {
                  href: "/intelligence",
                  name: "Live Intelligence",
                  desc: "Sortable, allowlisted operational SQL tables.",
                },
                {
                  href: "/alerts",
                  name: "Alerts Centre",
                  desc: "Acknowledge, resolve, and review history.",
                },
              ].map((ws) => (
                <Link
                  key={ws.href}
                  href={ws.href}
                  className="group flex items-center justify-between gap-4 px-4 py-3.5 transition-colors hover:bg-[#000F08]"
                >
                  <div>
                    <div className="text-sm font-medium text-[#E3DAC9]">{ws.name}</div>
                    <div className="text-xs text-[#D2D2D2]">{ws.desc}</div>
                  </div>
                  <span className="text-[#969696] transition-colors group-hover:text-[#E3DAC9]">→</span>
                </Link>
              ))}
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
