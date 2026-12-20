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
  const ragReadyDisplay = ragHealth
    ? ragHealth.ready
      ? "Ready"
      : "Not Ready"
    : "Unreachable";

  return (
    <AppShell
      title="Overview"
      subtitle="Live operational snapshot backed exclusively by real EventOps AI endpoints"
      actions={
        <Link
          href="/chat"
          className="rounded-lg bg-sky-600 px-3.5 py-2 text-xs font-medium text-white transition hover:bg-sky-500"
        >
          Ask AI Assistant
        </Link>
      }
    >
      <div className="space-y-6">
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="text-xs font-medium text-slate-400">Backend API</div>
            <div className="mt-2 text-2xl font-semibold text-white">
              {health ? "Online" : "Offline"}
            </div>
            <div className="mt-1 text-xs text-slate-500">
              {health ? `v${health.version} · ${health.environment}` : "Port 8000 unreachable"}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="text-xs font-medium text-slate-400">Active Capacity Alerts</div>
            <div className="mt-2 text-2xl font-semibold text-white">{activeAlertsDisplay}</div>
            <div className="mt-1 text-xs text-slate-500">
              {alertsHealth?.database_configured
                ? `Status: ${alertsHealth.status}`
                : "Awaiting DB / Demo mode"}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="text-xs font-medium text-slate-400">Warning Threshold</div>
            <div className="mt-2 text-2xl font-semibold text-white">{warningThresholdDisplay}</div>
            <div className="mt-1 text-xs text-slate-500">
              {alertsHealth ? `Every ${alertsHealth.monitor_interval_minutes} min` : "Unavailable"}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="text-xs font-medium text-slate-400">RAG Pipeline</div>
            <div className="mt-2 text-2xl font-semibold text-white">{ragReadyDisplay}</div>
            <div className="mt-1 truncate text-xs text-slate-500">
              {ragHealth ? ragHealth.namespace : "Unavailable"}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              System Integration Status
            </h2>
            <Link href="/status" className="text-xs text-sky-400 hover:text-sky-300">
              Detailed status →
            </Link>
          </div>
          {systemStatus ? (
            <SystemStatusPanel services={systemStatus.services} />
          ) : (
            <p className="mt-3 text-sm text-slate-400">
              Backend API is not currently reachable. Start FastAPI on port 8000 (or run{" "}
              <code className="text-slate-200">./scripts/start_demo.ps1</code>) to inspect live
              service readiness.
            </p>
          )}
        </section>

        <section className="grid gap-4 sm:grid-cols-3">
          <Link
            href="/knowledge"
            className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 transition hover:border-slate-700 hover:bg-slate-900"
          >
            <div className="text-sm font-medium text-white">Knowledge Base</div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Search indexed rulebooks, guidelines, and FAQs with chunk scores and page references.
            </p>
          </Link>
          <Link
            href="/intelligence"
            className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 transition hover:border-slate-700 hover:bg-slate-900"
          >
            <div className="text-sm font-medium text-white">Live Intelligence</div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Run structured read-only SQL queries for registrations, capacities, and schedules.
            </p>
          </Link>
          <Link
            href="/alerts"
            className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 transition hover:border-slate-700 hover:bg-slate-900"
          >
            <div className="text-sm font-medium text-white">Alerts Dashboard</div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Review active capacity alerts, inspect history, acknowledge, and resolve items.
            </p>
          </Link>
        </section>
      </div>
    </AppShell>
  );
}
