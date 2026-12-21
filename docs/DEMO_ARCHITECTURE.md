# Demo Architecture

The demo launcher sets both `APP_ENV=demo` and `DEMO_MODE=true`. In this explicit mode, the application uses an isolated demo environment with deterministic local adapters:

| Protocol / Layer | Production Adapter | Demo Adapter (`backend/app/demo/`) |
|---|---|---|
| `Embedder` | `GeminiEmbedder` by default; Sentence Transformers optional | `DeterministicDemoEmbedder` (32D hash) |
| `VectorStore` | `QdrantVectorStore` by default; Pinecone optional legacy adapter | `InMemoryVectorStore` |
| `LLMProvider` | `GeminiLLMProvider` by default; Hugging Face optional | `DeterministicDemoLLMProvider` (extractive) |
| `ReadOnlyQueryExecutor` | `NeonReadOnlyExecutor` | `DemoReadOnlyExecutor` (`data/demo/events.json`) |
| `AlertRepository` | `InMemoryAlertRepository` (current; no Neon persistence) | `InMemoryAlertRepository` |

**Real shared components used in Demo Mode:** `IngestionPipeline`, the configured chunker, `BM25Retriever`, `reciprocal_rank_fusion`, `HybridRetriever`, `validate_citations`, `GroundedAnswerGenerator`, `SQLIntelligenceTools`, `AlertEngine`, `EventOpsOrchestrator`, and FastAPI routes. Frontend page components remain in source, but middleware still redirects `/knowledge`, `/intelligence`, `/alerts`, and `/status` to `/`.

The demo data and deterministic model adapters are synthetic and are not live event data or a real generative model. Production never silently falls back to demo mode when demo mode is disabled.
