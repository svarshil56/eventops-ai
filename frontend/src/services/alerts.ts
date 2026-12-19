import { env } from "@/lib/env";
import type { AlertItem, AlertListResponse } from "@/types/alerts";

export async function fetchActiveAlerts(): Promise<AlertListResponse> {
  const response = await fetch(env.endpoints.alertsActive, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Failed to fetch active alerts (${response.status}).`);
  }
  return (await response.json()) as AlertListResponse;
}

export async function fetchAlertHistory(): Promise<AlertListResponse> {
  const response = await fetch(env.endpoints.alertsHistory, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Failed to fetch alert history (${response.status}).`);
  }
  return (await response.json()) as AlertListResponse;
}

export async function acknowledgeAlert(alertId: string): Promise<AlertItem> {
  const response = await fetch(env.endpoints.alertAcknowledge(alertId), { method: "PATCH" });
  if (!response.ok) {
    throw new Error(`Failed to acknowledge alert (${response.status}).`);
  }
  return (await response.json()) as AlertItem;
}

export async function resolveAlert(alertId: string): Promise<AlertItem> {
  const response = await fetch(env.endpoints.alertResolve(alertId), { method: "PATCH" });
  if (!response.ok) {
    throw new Error(`Failed to resolve alert (${response.status}).`);
  }
  return (await response.json()) as AlertItem;
}
