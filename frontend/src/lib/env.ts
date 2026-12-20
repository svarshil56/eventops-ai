/**
 * Public frontend environment and endpoint configuration.
 * Never place secrets in NEXT_PUBLIC_* variables.
 */
const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const env = {
  apiBaseUrl,
  requestTimeoutMs: 15_000,
  endpoints: {
    health: `${apiBaseUrl}/health`,
    ragSearch: `${apiBaseUrl}/api/rag/search`,
    ragAsk: `${apiBaseUrl}/api/rag/ask`,
    ragHealth: `${apiBaseUrl}/api/rag/health`,
    ragUpload: `${apiBaseUrl}/api/rag/upload`,
    ragUploads: `${apiBaseUrl}/api/rag/uploads`,
    ragUploadStatus: (jobId: string) =>
      `${apiBaseUrl}/api/rag/uploads/${encodeURIComponent(jobId)}`,
    intelligenceQuery: `${apiBaseUrl}/api/intelligence/query`,
    alertsActive: `${apiBaseUrl}/api/alerts/active`,
    alertsHistory: `${apiBaseUrl}/api/alerts/history`,
    alertsHealth: `${apiBaseUrl}/api/alerts/health`,
    alertAcknowledge: (id: string) => `${apiBaseUrl}/api/alerts/${encodeURIComponent(id)}/acknowledge`,
    alertResolve: (id: string) => `${apiBaseUrl}/api/alerts/${encodeURIComponent(id)}/resolve`,
    assistantQuery: `${apiBaseUrl}/api/assistant/query`,
    systemStatus: `${apiBaseUrl}/api/system/status`,
  },
} as const;
