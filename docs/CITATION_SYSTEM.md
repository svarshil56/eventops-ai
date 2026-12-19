# Citation System (Phase 4)

Implemented in `backend/app/rag/generation/citations.py`.

## Rules
1. Every model-emitted `chunk_id` is matched against the exact chunks retrieved for the current query.
2. Any ID not present in the retrieved evidence is stripped and counted in `invalid_citations_removed`.
3. Valid citations are deduplicated while preserving original `document_id`, `document_name`, `chunk_id`, `page_number`, `page_end`, `event_id`, and `source_reference`.
4. Page numbers are **never** fabricated (`None` if unavailable/non-positive).
5. If zero valid citations remain on a non-abstained model response, the system downgrades the response to `INSUFFICIENT_EVIDENCE`.
