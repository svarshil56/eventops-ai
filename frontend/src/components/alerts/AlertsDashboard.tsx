"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import {
  acknowledgeAlert,
  fetchActiveAlerts,
  fetchAlertHistory,
  resolveAlert,
} from "@/services/alerts";
import type { AlertItem } from "@/types/alerts";

const STATUS_BADGE: Record<string, string> = {
  ACTIVE: "bg-[#c84b31]/10 text-[#a53821] border-[#c84b31]/25",
  ACKNOWLEDGED: "bg-[#b45309]/10 text-[#92400e] border-[#b45309]/25",
  RESOLVED: "bg-[#2d6a4f]/10 text-[#1f513b] border-[#2d6a4f]/25",
};

export function AlertsDashboard() {
  const [tab, setTab] = useState<"active" | "history">("active");
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [databaseConfigured, setDatabaseConfigured] = useState<boolean>(true);
  const [monitoringStatus, setMonitoringStatus] = useState<string>("ready");
  const [loading, setLoading] = useState(true);
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = tab === "active" ? await fetchActiveAlerts() : await fetchAlertHistory();
      setAlerts(data.alerts);
      setDatabaseConfigured(data.database_configured);
      setMonitoringStatus(data.monitoring_status);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load alerts.");
      setAlerts([]);
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleAck(alertId: string) {
    if (pendingId) return;
    setPendingId(alertId);
    setFeedback(null);
    try {
      await acknowledgeAlert(alertId);
      setFeedback("Alert acknowledged.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to acknowledge alert.");
    } finally {
      setPendingId(null);
    }
  }

  async function handleResolve(alertId: string) {
    if (pendingId) return;
    setPendingId(alertId);
    setFeedback(null);
    try {
      await resolveAlert(alertId);
      setFeedback("Alert resolved and moved to history.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resolve alert.");
    } finally {
      setPendingId(null);
    }
  }

  return (
    <AppShell
      title="Alerts Centre"
      subtitle={
        monitoringStatus === "demo_mode"
          ? "DEMO DATA — NOT LIVE PRODUCTION DATABASE"
          : "Deterministic registration capacity threshold monitoring"
      }
      actions={
        <div className="flex gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-white p-0.5">
          <button
            type="button"
            onClick={() => setTab("active")}
            className={`rounded-md px-3 py-1 text-xs font-medium transition ${
              tab === "active" ? "bg-[#171614] text-[#f6f4ef]" : "text-[#5e5b55] hover:text-[#171614]"
            }`}
          >
            Active
          </button>
          <button
            type="button"
            onClick={() => setTab("history")}
            className={`rounded-md px-3 py-1 text-xs font-medium transition ${
              tab === "history"
                ? "bg-[#171614] text-[#f6f4ef]"
                : "text-[#5e5b55] hover:text-[#171614]"
            }`}
          >
            History
          </button>
        </div>
      }
    >
      <section className="space-y-4">
        {feedback ? (
          <div className="rounded-lg border border-[#2d6a4f]/25 bg-[#2d6a4f]/10 px-4 py-2.5 text-xs text-[#1f513b]">
            {feedback}
          </div>
        ) : null}

        {loading ? (
          <div className="space-y-3" aria-label="Loading alerts">
            {[0, 1].map((i) => (
              <div
                key={i}
                className="h-32 animate-pulse rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white/70"
              />
            ))}
          </div>
        ) : error ? (
          <div className="rounded-[var(--radius-card)] border border-[#9b2226]/25 bg-[#9b2226]/5 p-5 text-sm text-[#9b2226]">
            {error}
          </div>
        ) : !databaseConfigured && alerts.length === 0 ? (
          <div className="rounded-[var(--radius-card)] border border-[#b45309]/25 bg-[#fdf3e7] p-5 text-sm text-[#92400e]">
            Live database monitoring is currently unavailable because Neon PostgreSQL credentials
            are not yet configured.
          </div>
        ) : alerts.length === 0 ? (
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-6 text-sm text-[#5e5b55]">
            {tab === "active"
              ? "No active alerts. All monitored events are currently below the configured warning threshold."
              : "No historical alerts recorded yet."}
          </div>
        ) : (
          alerts.map((alert) => {
            const busy = pendingId === alert.alert_id;
            return (
              <article
                key={alert.alert_id}
                className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5 transition hover:border-[var(--border-strong)]"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-display text-2xl text-[#171614]">{alert.event_name}</h2>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${
                      STATUS_BADGE[alert.status] ?? "border-black/10 text-[#5e5b55]"
                    }`}
                  >
                    {alert.status}
                  </span>
                </div>
                <p className="mt-2 text-sm text-[#5e5b55]">{alert.message}</p>
                <div className="mt-4">
                  <div className="relative h-2 w-full overflow-hidden rounded-full bg-[#ebe7df]">
                    <div
                      className={`h-full rounded-full transition-all duration-300 ${
                        alert.current_utilisation >= alert.threshold
                          ? "bg-[#c84b31]"
                          : "bg-[#2d6a4f]"
                      }`}
                      style={{ width: `${Math.min(100, Math.max(0, alert.current_utilisation))}%` }}
                    />
                    <div
                      className="absolute inset-y-0 w-0.5 bg-[#171614]/70"
                      style={{ left: `${Math.min(100, alert.threshold)}%` }}
                      title={`Threshold: ${alert.threshold}%`}
                    />
                  </div>
                </div>
                <dl className="tabular-nums mt-4 grid gap-3 text-xs sm:grid-cols-4">
                  <div>
                    <dt className="text-[#8e8a82]">Registrations</dt>
                    <dd className="font-mono text-[#171614]">
                      {alert.current_registration_count} / {alert.capacity}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[#8e8a82]">Utilisation</dt>
                    <dd className="font-mono font-medium text-[#c84b31]">
                      {alert.current_utilisation}%
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[#8e8a82]">Threshold</dt>
                    <dd className="font-mono text-[#171614]">{alert.threshold}%</dd>
                  </div>
                  <div>
                    <dt className="text-[#8e8a82]">Created</dt>
                    <dd className="font-mono text-[#5e5b55]">{alert.created_at}</dd>
                  </div>
                </dl>
                {alert.status !== "RESOLVED" ? (
                  <div className="mt-4 flex gap-2">
                    {alert.status === "ACTIVE" ? (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleAck(alert.alert_id)}
                        className="rounded-lg border border-[var(--border-strong)] bg-white px-3 py-1.5 text-xs font-medium text-[#171614] hover:bg-[#ebe7df] disabled:opacity-50"
                      >
                        {busy ? "Updating…" : "Acknowledge"}
                      </button>
                    ) : null}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleResolve(alert.alert_id)}
                      className="rounded-lg border border-[#2d6a4f]/30 bg-[#2d6a4f]/10 px-3 py-1.5 text-xs font-medium text-[#1f513b] hover:bg-[#2d6a4f]/20 disabled:opacity-50"
                    >
                      {busy ? "Updating…" : "Resolve"}
                    </button>
                  </div>
                ) : null}
              </article>
            );
          })
        )}
      </section>
    </AppShell>
  );
}
