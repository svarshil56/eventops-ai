import { env } from "@/lib/env";
import type { RagSearchRequest, RagSearchResponse } from "@/types/rag";

export async function searchDocuments(payload: RagSearchRequest): Promise<RagSearchResponse> {
  const response = await fetch(`${env.apiBaseUrl}/api/rag/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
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
}
