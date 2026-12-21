# Hybrid Retrieval Architecture

```mermaid
flowchart LR
    Q["User Query + Filters"] --> D["Dense Retrieval (Gemini + Qdrant by default)"]
    Q --> B["BM25 Lexical Retrieval (LocalChunkStore)"]
    D --> RRF["Reciprocal Rank Fusion (rrf_k=60)"]
    B --> RRF
    RRF --> CE["Optional Cross-Encoder Reranker (disabled by default)"]
    CE --> OUT["Final Top-K with Explainable Provenance"]
```

The live service builds this retrieval path for `POST /api/rag/ask` and the assistant's document-query route. `POST /api/rag/search` intentionally remains dense-only.

## 1. Why BM25 Alongside Dense Retrieval?
Dense embeddings capture semantic paraphrases well but can miss exact event codes, acronyms, fee values, or specific rule labels. Okapi BM25 (`backend/app/rag/retrieval/bm25_retriever.py`) scores exact token overlap reproducibly from `LocalChunkStore` with zero extra database infrastructure.

## 2. How Reciprocal Rank Fusion (RRF) Works
Raw cosine scores and unbounded BM25 scores are **not** directly comparable. `backend/app/rag/retrieval/rrf.py` merges independent rankings solely by rank position:

\[
\text{RRF}(d) = \sum_{r \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + \text{rank}_r(d)}
\]

Default `RAG_RRF_K = 60`. Duplicates are removed by `chunk_id`, and each result records `sources` (`["dense"]`, `["bm25"]`, or `["dense", "bm25"]`), `dense_rank`, `bm25_rank`, `fusion_rank`, and `fusion_score`.

## 3. Optional Cross-Encoder Reranking
`backend/app/rag/reranking/cross_encoder.py` uses `cross-encoder/ms-marco-MiniLM-L-6-v2` on CPU (`RAG_RERANKER_ENABLED=false` by default). Cross-encoders attend jointly across `(query, chunk)` pairs for more accurate final ordering than bi-encoders.
- Loaded once lazily per instance.
- If unavailable or scoring fails, gracefully falls back to RRF ordering without crashing.
- Records `rerank_score`, `rerank_rank`, and latency in structured logs.

## 4. Computational Trade-offs
| Stage | Latency Profile | Infrastructure |
|---|---|---|
| BM25 | Very fast (in-memory CPU) | None (rebuilt from `LocalChunkStore`) |
| Dense | Network embedding + vector search | Gemini embeddings + Qdrant by default; optional legacy Sentence Transformers/Pinecone adapters |
| RRF | Sub-millisecond | None |
| Cross-Encoder | Higher CPU cost per candidate pair | Optional (`RAG_CANDIDATE_POOL_SIZE=20`) |

Gemini uses `gemini-embedding-001` with 3072 dimensions by default. The Qdrant collection dimension must match. Full text for the shared ingestion path is hydrated from `LocalChunkStore`; Qdrant stores the vector and source metadata.
