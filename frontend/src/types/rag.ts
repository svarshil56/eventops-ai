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

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: RagSearchResultItem[];
  error?: string;
}
