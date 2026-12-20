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
  ACTIVE: "bg-amber-950/70 text-amber-300 border-amber-700/60",
  ACKNOWLEDGED: "bg-sky-950/70 text-sky-300 border-sky-700/60",
  RESOLVED: "bg-emerald-950/70 text-emerald-300 border-emerald-700/60",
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
      title="Alerts Dashboard"
      subtitle={
        monitoringStatus === "demo_mode"
          ? "DEMO DATA — NOT LIVE PRODUCTION DATABASE"
          : "Deterministic registration capacity threshold monitoring"
      }
      actions={
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTab("active")}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              tab === "active" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
          >
            Active
          </button>
          <button
            type="button"
            onClick={() => setTab("history")}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              tab === "history" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
          >
            History
          </button>
        </div>
      }
    >
      <section className="space-y-4">
        {feedback ? (
          <div className="rounded-lg border border-emerald-800/70 bg-emerald-950/40 px-4 py-2.5 text-xs text-emerald-200">
            {feedback}
          </div>
        ) : null}

        {loading ? (
          <div className="space-y-3" aria-label="Loading alerts">
            {[0, 1].map((i) => (
              <div
                key={i}
                className="h-32 animate-pulse rounded-[var(--radius-card)] border border-white/[0.06] bg-white/[0.03]"
              />
            ))}
          </div>
        ) : error ? (
          <div className="rounded-xl border border-rose-800/70 bg-rose-950/40 p-5 text-sm text-rose-200">
            {error}
          </div>
        ) : !databaseConfigured && alerts.length === 0 ? (
          <div className="rounded-xl border border-amber-800/70 bg-amber-950/30 p-5 text-sm text-amber-200">
            Live database monitoring is currently unavailable because Neon PostgreSQL credentials
            are not yet configured.
          </div>
        ) : alerts.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 text-sm text-slate-300">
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
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-lg font-medium text-white">{alert.event_name}</h2>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                      STATUS_BADGE[alert.status] ?? "border-slate-700 text-slate-300"
                    }`}
                  >
                    {alert.status}
                  </span>
                </div>
                <p className="mt-2 text-sm text-slate-300">{alert.message}</p>
                <div className="mt-4">
                  <div className="relative h-2 w-full overflow-hidden rounded-full bg-white/[0.06]">
                    <div
                      className={`h-full rounded-full transition-all duration-300 ${
                        alert.current_utilisation >= alert.threshold
                          ? "bg-amber-400"
                          : "bg-sky-400"
                      }`}
                      style={{ width: `${Math.min(100, Math.max(0, alert.current_utilisation))}%` }}
                    />
                    <div
                      className="absolute inset-y-0 w-0.5 bg-white/70"
                      style={{ left: `${Math.min(100, alert.threshold)}%` }}
                      title={`Threshold: ${alert.threshold}%`}
                    />
                  </div>
                </div>
                <dl className="tabular-nums mt-4 grid gap-3 text-xs sm:grid-cols-4">
                  <div>
                    <dt className="text-slate-500">Registrations</dt>
                    <dd className="font-mono text-slate-200">
                      {alert.current_registration_count} / {alert.capacity}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Utilisation</dt>
                    <dd className="font-mono text-amber-300">{alert.current_utilisation}%</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Threshold</dt>
                    <dd className="font-mono text-slate-200">{alert.threshold}%</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Created</dt>
                    <dd className="font-mono text-slate-400">{alert.created_at}</dd>
                  </div>
                </dl>
                {alert.status !== "RESOLVED" ? (
                  <div className="mt-4 flex gap-2">
                    {alert.status === "ACTIVE" ? (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleAck(alert.alert_id)}
                        className="rounded-lg border border-sky-700 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-sky-950/60 disabled:opacity-50"
                      >
                        {busy ? "Updating…" : "Acknowledge"}
                      </button>
                    ) : null}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleResolve(alert.alert_id)}
                      className="rounded-lg border border-emerald-700 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-950/60 disabled:opacity-50"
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
