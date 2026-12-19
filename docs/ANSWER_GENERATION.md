# Grounded Answer Generation (Phase 4)

```mermaid
flowchart LR
    Q["User Question"] --> H["Hybrid Retrieval (Dense + BM25 + RRF + Optional CE)"]
    H --> EV["Evidence Pre-Check"]
    EV -->|Insufficient| AB["INSUFFICIENT_EVIDENCE"]
    EV -->|Sufficient| P["Prompt Builder (v1.0.0)"]
    P --> LLM["HuggingFaceInferenceProvider"]
    LLM --> CV["Strict Citation Validator"]
    CV --> ST["ANSWERED / CONFLICTING_EVIDENCE / INSUFFICIENT_EVIDENCE"]
```

## Components
- **Provider interface:** `backend/app/rag/generation/base.py`
- **Hugging Face adapter:** `backend/app/rag/generation/huggingface_provider.py` (reuses `httpx.Client`, bounded retries, configurable `LLM_MODEL_NAME`, `LLM_TEMPERATURE`, `LLM_MAX_OUTPUT_TOKENS`, `LLM_TIMEOUT_SECONDS`)
- **Prompts:** `backend/app/rag/generation/prompts.py` (`PROMPT_VERSION = "1.0.0"`)
- **Orchestrator:** `backend/app/rag/generation/answer_generator.py`
- **API:** `POST /api/rag/ask` (preserves `POST /api/rag/search`)

## Status
- Fully unit-tested with mocked providers and HTTP transports.
- Live Hugging Face inference is **pending** `HF_TOKEN` and live Pinecone retrieval.
