import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { Badge } from "@/components/ui/Badge";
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
      subtitle="Editorial overview backed exclusively by EventOps AI endpoints"
      actions={
        <Link
          href="/chat"
          className="rounded-[var(--radius-control)] bg-[#171614] px-3.5 py-2 text-xs font-medium text-[#f6f4ef] transition hover:bg-[#c84b31] active:scale-[0.98]"
        >
          Ask AI Assistant
        </Link>
      }
    >
      <div className="space-y-10">
        {/* Editorial Hero Summary */}
        <section className="flex flex-col justify-between gap-6 border-b border-[var(--border-subtle)] pb-9 lg:flex-row lg:items-end">
          <div className="max-w-2xl space-y-3">
            <Badge tone={health ? "success" : "warning"}>
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health ? "bg-[#2d6a4f]" : "bg-[#b45309]"
                }`}
              />
              {health ? `API Online · ${health.environment}` : "API Unreachable"}
            </Badge>
            <h2 className="font-display text-5xl leading-[1.03] tracking-tight text-[#171614] sm:text-6xl">
              Precision intelligence for <span className="italic text-[#c84b31]">live events.</span>
            </h2>
            <p className="max-w-xl text-sm leading-relaxed text-[#5e5b55]">
              Query event rulebooks with verified citations, inspect read-only registration
              metrics, and act on deterministic capacity alerts from one calm workspace.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              href="/intelligence"
              className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-white px-4 py-2 text-xs font-medium text-[#171614] transition hover:bg-[#ebe7df]"
            >
              Live Intelligence
            </Link>
            <Link
              href="/alerts"
              className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-white px-4 py-2 text-xs font-medium text-[#171614] transition hover:bg-[#ebe7df]"
            >
              Alerts ({activeAlertsDisplay})
            </Link>
          </div>
        </section>

        {/* Hairline-Divided Metric Strip */}
        <section className="grid grid-cols-2 divide-x divide-[var(--border-subtle)] border-b border-[var(--border-subtle)] pb-9 lg:grid-cols-4">
          <div className="pr-6">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[#8e8a82]">
              Backend API
            </div>
            <div className="font-display tabular-nums mt-2 text-4xl text-[#171614]">
              {health ? "Online" : "Offline"}
            </div>
            <div className="mt-1 text-xs text-[#5e5b55]">
              {health ? `v${health.version}` : "Port 8000 unreachable"}
            </div>
          </div>

          <div className="px-6">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[#8e8a82]">
              Active Alerts
            </div>
            <div className="font-display tabular-nums mt-2 text-4xl text-[#c84b31]">
              {activeAlertsDisplay}
            </div>
            <div className="mt-1 text-xs text-[#5e5b55]">
              {alertsHealth?.database_configured
                ? alertsHealth.status
                : "Awaiting DB / Demo mode"}
            </div>
          </div>

          <div className="pr-6 pt-6 lg:px-6 lg:pt-0">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[#8e8a82]">
              Warning Threshold
            </div>
            <div className="font-display tabular-nums mt-2 text-4xl text-[#171614]">
              {warningThresholdDisplay}
            </div>
            <div className="mt-1 text-xs text-[#5e5b55]">
              {alertsHealth ? `Every ${alertsHealth.monitor_interval_minutes} min` : "Unavailable"}
            </div>
          </div>

          <div className="pl-6 pt-6 lg:pt-0">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[#8e8a82]">
              RAG Pipeline
            </div>
            <div className="font-display tabular-nums mt-2 text-4xl text-[#171614]">
              {ragReadyDisplay}
            </div>
            <div className="mt-1 truncate text-xs text-[#5e5b55]">
              {ragHealth ? ragHealth.namespace : "Unavailable"}
            </div>
          </div>
        </section>

        {/* System Status & Workspace Index */}
        <section className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-[#171614]">Integration Readiness</h3>
              <Link href="/status" className="text-xs text-[#c84b31] hover:underline">
                Inspect all →
              </Link>
            </div>
            {systemStatus ? (
              <SystemStatusPanel services={systemStatus.services} />
            ) : (
              <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 text-xs text-[#5e5b55]">
                Backend API unreachable. Start FastAPI on port 8000 (or run{" "}
                <code className="text-[#171614]">./scripts/start_demo.ps1</code>) to inspect live
                service status.
              </div>
            )}
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-medium text-[#171614]">Workspaces</h3>
            <div className="divide-y divide-[var(--border-subtle)] overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white">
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
                  className="flex items-center justify-between gap-4 px-4 py-3.5 transition hover:bg-[#f6f4ef]"
                >
                  <div>
                    <div className="text-sm font-medium text-[#171614]">{ws.name}</div>
                    <div className="text-xs text-[#5e5b55]">{ws.desc}</div>
                  </div>
                  <span className="text-[#c84b31]">→</span>
                </Link>
              ))}
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
