# Integration Status (Full Repository Audit)

| Component | Implementation | Unit / Mock Tests | Live External Verification |
|---|---|---|---|
| FastAPI core, config, CORS, `X-Request-ID` | Complete | Passed | Local only |
| Document loaders, cleaner, fixed chunker, CLI | Complete | Passed | Pending real docs |
| `SentenceTransformerEmbedder` | Complete | Mock-tested | Pending `requirements-rag.txt` |
| `PineconeVectorStore` & `provision_pinecone.py` | Complete | Mock-tested | Pending Pinecone credentials |
| `BM25Retriever` (Okapi BM25) | Complete | Passed locally | Pending real docs |
| `reciprocal_rank_fusion` & `HybridRetriever` | Complete | Mock-tested | Pending Pinecone credentials |
| `CrossEncoderReranker` (CPU, optional) | Complete | Mock-tested | Pending live model run |
| Grounded LLM generation, citations, abstention | Complete | Mock-tested | Pending `HF_TOKEN` |
| Evaluation metrics & runner (`run.py`) | Complete | Passed | Pending verified dataset |
| Read-only Neon executor & SQL registry | Complete | Mock-tested | Pending `DATABASE_URL` |
| Proactive capacity alerts & scheduler | Complete | Mock-tested | Pending `DATABASE_URL` + schema approval |
| Unified Orchestrator (`/api/assistant/query`) | Complete | E2E mock-tested | Pending credentials |
| System Status (`/api/system/status`) | Complete | Passed | Accurate honest status |
| Frontend (`/`, `/chat`, `/alerts`) | Complete | Built & linted | Pending live backend/services |
