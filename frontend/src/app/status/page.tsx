import { AppShell } from "@/components/layout/AppShell";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { fetchSystemStatus } from "@/services/assistant";
import { fetchAlertsHealth, fetchBackendHealth, fetchRagHealth } from "@/services/health";

export default async function StatusPage() {
  const [health, systemStatus, ragHealth, alertsHealth] = await Promise.all([
    fetchBackendHealth(),
    fetchSystemStatus(),
    fetchRagHealth(),
    fetchAlertsHealth(),
  ]);

  return (
    <AppShell
      title="System Status"
      subtitle="Honest operational readiness directly from backend health endpoints"
    >
      <div className="space-y-6">
        <section className="space-y-3">
          <h2 className="text-sm font-medium text-[#171614]">Core Services</h2>
          {systemStatus ? (
            <SystemStatusPanel services={systemStatus.services} />
          ) : (
            <p className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 text-sm text-[#92400e]">
              Backend API unreachable at configured NEXT_PUBLIC_API_URL.
            </p>
          )}
        </section>

        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 text-xs">
            <h3 className="font-mono font-semibold text-[#171614]">GET /health</h3>
            {health ? (
              <dl className="mt-2 space-y-1 text-[#5e5b55]">
                <div>Status: {health.status}</div>
                <div>Version: {health.version}</div>
                <div>Env: {health.environment}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#8e8a82]">Unreachable</p>
            )}
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 text-xs">
            <h3 className="font-mono font-semibold text-[#171614]">GET /api/rag/health</h3>
            {ragHealth ? (
              <dl className="mt-2 space-y-1 text-[#5e5b55]">
                <div>Model: {ragHealth.embedding_model}</div>
                <div>Namespace: {ragHealth.namespace}</div>
                <div>
                  Chunking: {ragHealth.chunk_size_tokens} / {ragHealth.chunk_overlap_tokens}
                </div>
                <div>Ready: {ragHealth.ready ? "Yes" : "No"}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#8e8a82]">Unreachable</p>
            )}
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 text-xs">
            <h3 className="font-mono font-semibold text-[#171614]">GET /api/alerts/health</h3>
            {alertsHealth ? (
              <dl className="mt-2 space-y-1 text-[#5e5b55]">
                <div>Status: {alertsHealth.status}</div>
                <div>Threshold: {alertsHealth.warning_threshold}%</div>
                <div>Interval: {alertsHealth.monitor_interval_minutes} min</div>
                <div>Scheduler running: {alertsHealth.scheduler_running ? "Yes" : "No"}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#8e8a82]">Unreachable</p>
            )}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
