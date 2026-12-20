# Demo Architecture

Demo mode (`APP_ENV=demo`, `DEMO_MODE=true`) swaps **only the external adapters**, reusing every real pipeline component and protocol:

| Protocol / Layer | Production Adapter | Demo Adapter (`backend/app/demo/`) |
|---|---|---|
| `Embedder` | `SentenceTransformerEmbedder` | `DeterministicDemoEmbedder` (32D hash) |
| `VectorStore` | `PineconeVectorStore` | `InMemoryVectorStore` |
| `LLMProvider` | `HuggingFaceInferenceProvider` | `DeterministicDemoLLMProvider` (extractive) |
| `ReadOnlyQueryExecutor` | `NeonReadOnlyExecutor` | `DemoReadOnlyExecutor` (`data/demo/events.json`) |
| `AlertRepository` | Future Neon `eventops_ai.alerts` | `InMemoryAlertRepository` |

**Real shared components used identically in Demo Mode:** `IngestionPipeline`, `FixedSizeChunker`, `BM25Retriever`, `reciprocal_rank_fusion`, `HybridRetriever`, `validate_citations`, `GroundedAnswerGenerator`, `SQLIntelligenceTools`, `AlertEngine`, `EventOpsOrchestrator`, and all FastAPI routes / Next.js pages.

Production never silently falls back to demo mode when `DEMO_MODE=false`.
