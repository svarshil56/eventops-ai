import { getAuthHeaders } from "@/lib/auth";
import { env } from "@/lib/env";
import type {
  IntelligenceQueryRequest,
  IntelligenceQueryResponse,
  RagAskRequest,
  RagAskResponse,
  RagSearchRequest,
  RagSearchResponse,
} from "@/types/rag";

async function postJson<TResponse>(url: string, payload: unknown): Promise<TResponse> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), env.requestTimeoutMs);

  try {
    const headers = await getAuthHeaders({ "Content-Type": "application/json" });
    const response = await fetch(url, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `Request failed (${response.status}).`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body.detail) {
          detail = body.detail;
        }
      } catch {
        // Keep generic error detail when response body is not JSON.
      }
      throw new Error(detail);
    }

    return (await response.json()) as TResponse;
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("Request timed out. Please try again.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export function searchDocuments(payload: RagSearchRequest): Promise<RagSearchResponse> {
  return postJson<RagSearchResponse>(env.endpoints.ragSearch, payload);
}

export function askQuestion(payload: RagAskRequest): Promise<RagAskResponse> {
  return postJson<RagAskResponse>(env.endpoints.ragAsk, payload);
}

export function queryIntelligence(
  payload: IntelligenceQueryRequest,
): Promise<IntelligenceQueryResponse> {
  return postJson<IntelligenceQueryResponse>(env.endpoints.intelligenceQuery, payload);
}
