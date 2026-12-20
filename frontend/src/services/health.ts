import { env } from "@/lib/env";
import type { HealthResponse } from "@/types/health";

export interface RagHealthResponse {
  embedding_model: string;
  embedding_available: boolean;
  pinecone_configured: boolean;
  pinecone_available: boolean;
  namespace: string;
  chunk_size_tokens: number;
  chunk_overlap_tokens: number;
  ready: boolean;
}

export interface AlertsHealthResponse {
  status: string;
  database_configured: boolean;
  warning_threshold: number;
  monitor_interval_minutes: number;
  scheduler_running: boolean;
  active_alert_count: number;
  last_evaluation_status: string | null;
  last_evaluation_at: string | null;
}

async function safeGetJson<T>(url: string): Promise<T | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const response = await fetch(url, { cache: "no-store", signal: controller.signal });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as T;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export function fetchBackendHealth(): Promise<HealthResponse | null> {
  return safeGetJson<HealthResponse>(env.endpoints.health);
}

export function fetchRagHealth(): Promise<RagHealthResponse | null> {
  return safeGetJson<RagHealthResponse>(env.endpoints.ragHealth);
}

export function fetchAlertsHealth(): Promise<AlertsHealthResponse | null> {
  return safeGetJson<AlertsHealthResponse>(env.endpoints.alertsHealth);
}
