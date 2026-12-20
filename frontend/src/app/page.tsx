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
  const ragReadyDisplay = ragHealth
    ? ragHealth.ready
      ? "Ready"
      : "Pending"
    : "Offline";

  return (
    <AppShell
      title="Command Centre"
      subtitle="Real-time overview backed exclusively by EventOps AI endpoints"
      actions={
        <Link
          href="/chat"
          className="rounded-[var(--radius-control)] bg-sky-500 px-3.5 py-2 text-xs font-medium text-zinc-950 transition hover:bg-sky-400 active:scale-[0.98]"
        >
          Ask AI Assistant
        </Link>
      }
    >
      <div className="space-y-10">
        {/* Editorial Hero Summary */}
        <section className="flex flex-col justify-between gap-6 border-b border-[var(--border-subtle)] pb-8 lg:flex-row lg:items-end">
          <div className="max-w-2xl space-y-3">
            <Badge tone={health ? "success" : "warning"}>
              <span
                className={`h-1.5 w-1.5 rounded-full ${health ? "bg-emerald-400" : "bg-amber-400"}`}
              />
              {health ? `API Online · ${health.environment}` : "API Unreachable"}
            </Badge>
            <h2 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">
              Precision intelligence for live event operations.
            </h2>
            <p className="text-sm leading-relaxed text-zinc-400">
              Query event rulebooks with verified citations, inspect read-only registration
              metrics, and act on deterministic capacity alerts from one calm workspace.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              href="/intelligence"
              className="rounded-[var(--radius-control)] border border-white/10 bg-white/[0.04] px-4 py-2 text-xs font-medium text-zinc-200 transition hover:bg-white/[0.08]"
            >
              Live Intelligence
            </Link>
            <Link
              href="/alerts"
              className="rounded-[var(--radius-control)] border border-white/10 bg-white/[0.04] px-4 py-2 text-xs font-medium text-zinc-200 transition hover:bg-white/[0.08]"
            >
              Alerts ({activeAlertsDisplay})
            </Link>
          </div>
        </section>

        {/* Hairline-Divided Metric Strip (no heavy boxes) */}
        <section className="grid grid-cols-2 divide-x divide-[var(--border-subtle)] border-b border-[var(--border-subtle)] pb-8 lg:grid-cols-4">
          <div className="pr-6">
            <div
              className="text-[11px] font-medium uppercase tracking-wider text-zinc-500"
              title="Current FastAPI backend liveness"
            >
              Backend API
            </div>
            <div className="tabular-nums mt-2 text-2xl font-semibold tracking-tight text-white">
              {health ? "Online" : "Offline"}
            </div>
            <div className="mt-1 text-xs text-zinc-500">
              {health ? `v${health.version}` : "Port 8000 unreachable"}
            </div>
          </div>

          <div className="px-6">
            <div
              className="text-[11px] font-medium uppercase tracking-wider text-zinc-500"
              title="Events currently at or above the configured registration threshold"
            >
              Active Alerts
            </div>
            <div className="tabular-nums mt-2 text-2xl font-semibold tracking-tight text-white">
              {activeAlertsDisplay}
            </div>
            <div className="mt-1 text-xs text-zinc-500">
              {alertsHealth?.database_configured
                ? alertsHealth.status
                : "Awaiting DB / Demo mode"}
            </div>
          </div>

          <div className="pt-6 pr-6 lg:pt-0 lg:px-6">
            <div
              className="text-[11px] font-medium uppercase tracking-wider text-zinc-500"
              title="Configured registration capacity alert threshold"
            >
              Warning Threshold
            </div>
            <div className="tabular-nums mt-2 text-2xl font-semibold tracking-tight text-white">
              {warningThresholdDisplay}
            </div>
            <div className="mt-1 text-xs text-zinc-500">
              {alertsHealth ? `Every ${alertsHealth.monitor_interval_minutes} min` : "Unavailable"}
            </div>
          </div>

          <div className="pt-6 pl-6 lg:pt-0">
            <div
              className="text-[11px] font-medium uppercase tracking-wider text-zinc-500"
              title="Readiness of embeddings and vector store"
            >
              RAG Pipeline
            </div>
            <div className="tabular-nums mt-2 text-2xl font-semibold tracking-tight text-white">
              {ragReadyDisplay}
            </div>
            <div className="mt-1 truncate text-xs text-zinc-500">
              {ragHealth ? ragHealth.namespace : "Unavailable"}
            </div>
          </div>
        </section>

        {/* System Status & Workspace Links */}
        <section className="grid gap-8 lg:grid-cols-[1.6fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-zinc-200">Integration Readiness</h3>
              <Link href="/status" className="text-xs text-sky-400 hover:text-sky-300">
                Inspect all →
              </Link>
            </div>
            {systemStatus ? (
              <SystemStatusPanel services={systemStatus.services} />
            ) : (
              <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 text-xs text-zinc-400">
                Backend API unreachable. Start FastAPI on port 8000 (or run{" "}
                <code className="text-zinc-200">./scripts/start_demo.ps1</code>) to inspect live
                service status.
              </div>
            )}
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-medium text-zinc-200">Workspaces</h3>
            <div className="divide-y divide-[var(--border-subtle)] overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
              {[
                {
                  href: "/chat",
                  name: "AI Assistant",
                  desc: "Unified RAG, live SQL, and capacity answers.",
                },
                {
                  href: "/knowledge",
                  name: "Knowledge Base",
                  desc: "Semantic chunk search with page citations.",
                },
                {
                  href: "/intelligence",
                  name: "Live Intelligence",
                  desc: "Sortable, allowlisted operational SQL tables.",
                },
                {
                  href: "/alerts",
                  name: "Alerts Centre",
                  desc: "Acknowledge, resolve, and review alert history.",
                },
              ].map((ws) => (
                <Link
                  key={ws.href}
                  href={ws.href}
                  className="flex items-center justify-between gap-4 px-4 py-3.5 transition hover:bg-white/[0.03]"
                >
                  <div>
                    <div className="text-sm font-medium text-zinc-100">{ws.name}</div>
                    <div className="text-xs text-zinc-500">{ws.desc}</div>
                  </div>
                  <span className="text-zinc-600">→</span>
                </Link>
              ))}
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
