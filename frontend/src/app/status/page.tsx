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
      subtitle="Live readiness across Neon PostgreSQL, Qdrant Cloud, Gemini AI, and Clerk"
    >
      <div className="space-y-6">
        <section className="space-y-3">
          <h2 className="text-sm font-medium text-[#E3DAC9]">Core Services</h2>
          {systemStatus ? (
            <SystemStatusPanel services={systemStatus.services} />
          ) : (
            <p className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5 text-sm text-[#D2D2D2]">
              Backend API is currently unreachable.
            </p>
          )}
        </section>

        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5 text-xs">
            <h3 className="font-semibold text-[#E3DAC9]">API Runtime</h3>
            {health ? (
              <dl className="mt-2 space-y-1 text-[#D2D2D2]">
                <div>Status: {health.status}</div>
                <div>Version: {health.version}</div>
                <div>Environment: {health.environment}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#969696]">Unreachable</p>
            )}
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5 text-xs">
            <h3 className="font-semibold text-[#E3DAC9]">RAG &amp; Qdrant</h3>
            {ragHealth ? (
              <dl className="mt-2 space-y-1 text-[#D2D2D2]">
                <div>Embedding Model: {ragHealth.embedding_model}</div>
                <div>Namespace: {ragHealth.namespace}</div>
                <div>
                  Chunking: {ragHealth.chunk_size_tokens} / {ragHealth.chunk_overlap_tokens}
                </div>
                <div>Ready: {ragHealth.ready ? "Yes" : "No"}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#969696]">Unreachable</p>
            )}
          </div>

          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5 text-xs">
            <h3 className="font-semibold text-[#E3DAC9]">Alerts Monitor</h3>
            {alertsHealth ? (
              <dl className="mt-2 space-y-1 text-[#D2D2D2]">
                <div>Status: {alertsHealth.status}</div>
                <div>Warning Threshold: {alertsHealth.warning_threshold}%</div>
                <div>Interval: {alertsHealth.monitor_interval_minutes} min</div>
                <div>Scheduler running: {alertsHealth.scheduler_running ? "Yes" : "No"}</div>
              </dl>
            ) : (
              <p className="mt-2 text-[#969696]">Unreachable</p>
            )}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
