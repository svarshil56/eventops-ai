# Abstention & Conflict Strategy (Phase 4)

Implemented in `backend/app/rag/generation/abstention.py`.

## Explicit Answer Statuses
| Status | Trigger |
|---|---|
| `ANSWERED` | Sufficient evidence, model answered, and >= 1 verified citation |
| `INSUFFICIENT_EVIDENCE` | Retrieved chunks below `RAG_MIN_EVIDENCE_CHUNKS`/`RAG_MIN_RELEVANCE_SCORE`, model abstained, or zero valid citations |
| `CONFLICTING_EVIDENCE` | Model detected contradictory statements across retrieved sources (cites all conflicting sources) |
| `GENERATION_FAILED` | Provider timeout, network failure, HTTP error, or malformed JSON response |

## Threshold Configuration
- `RAG_MIN_EVIDENCE_CHUNKS` (default: `1`)
- `RAG_MIN_RELEVANCE_SCORE` (default: `0.0`)
