import type { CitationItem } from "@/types/rag";

export type AssistantIntent =
  | "FESTIVAL_QUERY"
  | "DOCUMENT_QUERY"
  | "DATABASE_QUERY"
  | "COMBINED_QUERY"
  | "ALERT_QUERY"
  | "UNSUPPORTED_QUERY";

export interface AssistantQueryRequest {
  question: string;
  context_messages?: string[];
  top_k?: number;
  document_type?: string;
}

export interface AssistantQueryResponse {
  request_id: string;
  intent: AssistantIntent;
  answer: string;
  status: string;
  sources: {
    festival?: { references: { title: string; url: string }[] };
    database?: {
      status: string;
      retrieved_at?: string;
      metrics?: Record<string, unknown>[];
      error?: string;
    };
    documents?: {
      status: string;
      abstained?: boolean;
      conflict_detected?: boolean;
      citations?: CitationItem[];
      error?: string;
    };
    alerts?: {
      status: string;
      active_count?: number;
      error?: string;
    };
  };
  execution: {
    database_executed: boolean;
    rag_executed: boolean;
    alerts_executed: boolean;
    resolved_from_context: boolean;
  };
  latencies_ms: Record<string, number>;
  warnings: string[];
}

export interface ServiceStatusItem {
  name: string;
  configured: boolean;
  operational: boolean;
  detail: string;
}

export interface SystemStatusResponse {
  services: ServiceStatusItem[];
}
