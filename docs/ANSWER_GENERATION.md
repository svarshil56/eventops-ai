# Grounded Answer Generation

```mermaid
flowchart LR
    Q["User Question"] --> H["Hybrid Retrieval (Dense + BM25 + RRF + Optional CE)"]
    H --> EV["Evidence Pre-Check"]
    EV -->|Insufficient| AB["INSUFFICIENT_EVIDENCE"]
    EV -->|Sufficient| P["Prompt Builder (v1.3.0)"]
    P --> LLM["Gemini by default; Hugging Face optional"]
    LLM --> CV["Strict Citation Validator"]
    CV --> ST["ANSWERED / CONFLICTING_EVIDENCE / INSUFFICIENT_EVIDENCE"]
```

## Components
- **Provider interface:** `backend/app/rag/generation/base.py`
- **Gemini adapter:** `backend/app/rag/generation/gemini_provider.py` (preferred when `GEMINI_API_KEY` is configured)
- **Hugging Face adapter:** `backend/app/rag/generation/huggingface_provider.py` (optional; configure `HF_TOKEN` and an appropriate `LLM_MODEL_NAME`)
- **Prompts:** `backend/app/rag/generation/prompts.py` (`PROMPT_VERSION = "1.3.0"`; preserves category boundaries in rosters and directories)
- **Orchestrator:** `backend/app/rag/generation/answer_generator.py`
- **API:** `POST /api/rag/ask` uses hybrid retrieval and answer generation; `POST /api/rag/search` returns dense search results without generation.

## Status
- Citations are checked against the exact retrieved chunks; invalid citation IDs are removed, and unsupported answers abstain.
- Provider availability depends on credentials. An authenticated operator can check `/api/rag/health` for embedding/vector readiness and `/api/system/status` for configured providers.
- Evaluation code exists, but no manually verified benchmark scores are published in this repository.
