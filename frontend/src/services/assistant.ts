import { getAuthHeaders } from "@/lib/auth";
import { env } from "@/lib/env";
import type {
  AssistantQueryRequest,
  AssistantQueryResponse,
  SystemStatusResponse,
} from "@/types/assistant";

export async function queryAssistant(
  payload: AssistantQueryRequest,
): Promise<AssistantQueryResponse> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), env.requestTimeoutMs);
  try {
    const headers = await getAuthHeaders({ "Content-Type": "application/json" });
    const response = await fetch(env.endpoints.assistantQuery, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    if (!response.ok) {
      throw new Error(`Assistant request failed (${response.status}).`);
    }
    return (await response.json()) as AssistantQueryResponse;
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("Assistant request timed out. Please try again.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchSystemStatus(): Promise<SystemStatusResponse | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const response = await fetch(env.endpoints.systemStatus, {
      cache: "no-store",
      signal: controller.signal,
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as SystemStatusResponse;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}
