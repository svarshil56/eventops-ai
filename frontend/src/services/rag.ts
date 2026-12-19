import { env } from "@/lib/env";
import type { RagSearchRequest, RagSearchResponse } from "@/types/rag";

export async function searchDocuments(payload: RagSearchRequest): Promise<RagSearchResponse> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), env.requestTimeoutMs);

  try {
    const response = await fetch(env.endpoints.ragSearch, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `Search request failed (${response.status}).`;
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

    return (await response.json()) as RagSearchResponse;
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("Search request timed out. Please try again.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
