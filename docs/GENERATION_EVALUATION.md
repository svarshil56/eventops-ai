# Generation Evaluation (Phase 4)

> **Status:** `METRICS IMPLEMENTED — NO REAL BENCHMARK SCORES RECORDED YET`

Separated from retrieval evaluation (`docs/RAG_EVALUATION.md`).
Implemented in `backend/app/rag/evaluation/generation_metrics.py`:

- **Citation Accuracy** — Fraction of valid emitted citations matching verified expected chunks.
- **Citation Completeness** — Fraction of verified expected chunks actually cited.
- **Abstention Accuracy** — Fraction of `(expected_abstain, actual_abstain)` pairs classified accurately.
- **Unsupported Claim Rate** — Ratio of stripped invalid citations to total citations attempted by the model.

Live faithfulness and answer-correctness evaluation await real documents, `HF_TOKEN`, and manually verified ground-truth answers.
