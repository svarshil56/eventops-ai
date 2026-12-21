export interface RagSearchRequest {
  query: string;
  top_k?: number;
  event_id?: string;
  document_type?: string;
}

export interface RagSearchResultItem {
  chunk_id: string;
  document_id: string;
  document_name: string;
  document_type: string;
  page_number: number;
  page_end: number;
  chunk_index: number;
  score: number;
  text: string;
  source_reference: string;
  event_id: string | null;
  event_name: string | null;
}

export interface RagSearchResponse {
  query: string;
  top_k: number;
  results: RagSearchResultItem[];
}

export type AnswerStatus =
  | "ANSWERED"
  | "INSUFFICIENT_EVIDENCE"
  | "CONFLICTING_EVIDENCE"
  | "GENERATION_FAILED";

export interface RagAskRequest {
  question: string;
  top_k?: number;
  event_id?: string;
  document_type?: string;
}

export interface CitationItem {
  document_id: string;
  document_name: string;
  chunk_id: string;
  page_number: number | null;
  page_end: number | null;
  event_id: string | null;
  source_reference: string;
  excerpt?: string | null;
}

export interface RagAskResponse {
  question: string;
  status: AnswerStatus;
  answer: string;
  abstained: boolean;
  conflict_detected: boolean;
  citations: CitationItem[];
  invalid_citations_removed: number;
  prompt_version: string;
  model_name: string | null;
  retrieval_latency_ms: number;
  generation_latency_ms: number | null;
}

export type SourceType = "database" | "document" | "combined" | "unsupported";

export interface IntelligenceQueryRequest {
  question: string;
  top_k?: number;
  document_type?: string;
}

export interface IntelligenceQueryResponse {
  answer: string;
  source_type: SourceType;
  status: string;
  data_retrieved_at: string | null;
  metrics: Record<string, unknown>[];
  citations: CitationItem[];
  warnings: string[];
}

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  status?: AnswerStatus;
  sourceType?: SourceType;
  dataRetrievedAt?: string | null;
  metrics?: Record<string, unknown>[];
  warnings?: string[];
  conflictDetected?: boolean;
  answerCitations?: CitationItem[];
  references?: { title: string; url: string }[];
  citations?: RagSearchResultItem[];
  error?: string;
}
