"""Isolated demo environment bootstrap (never touches production Neon/Pinecone/HF)."""

from __future__ import annotations

import logging
import shutil
from functools import lru_cache
from pathlib import Path

from app.alerts.engine import AlertEngine
from app.alerts.repository import InMemoryAlertRepository
from app.demo.providers import (
    DemoReadOnlyExecutor,
    DeterministicDemoEmbedder,
    DeterministicDemoLLMProvider,
)
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.orchestration.orchestrator import EventOpsOrchestrator
from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.retrieval.bm25_retriever import BM25Retriever
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.hybrid_retriever import HybridRetriever
from app.rag.vector_store.chunk_store import LocalChunkStore
from app.rag.vector_store.in_memory_store import InMemoryVectorStore

logger = logging.getLogger(__name__)

DEMO_NAMESPACE = "eventops-demo-isolated"


def resolve_demo_root() -> Path:
    """Locate repository `data/demo/` directory reliably regardless of CWD."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "data" / "demo"
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError("Could not locate data/demo directory.")


class DemoEnvironment:
    """Self-contained local demo runtime reusing all real EventOps AI interfaces."""

    def __init__(self, demo_root: Path | None = None, warning_threshold: float = 85.0) -> None:
        self.demo_root = demo_root or resolve_demo_root()
        self.state_dir = self.demo_root / ".state"
        self.docs_dir = self.demo_root / "documents"
        self.events_path = self.demo_root / "events.json"

        self.embedder = DeterministicDemoEmbedder()
        self.vector_store = InMemoryVectorStore()
        self.chunk_store = LocalChunkStore(self.state_dir / "chunks_store.json")
        self.manifest_path = self.state_dir / "ingestion_manifest.json"

        pipeline = IngestionPipeline(
            chunker=FixedSizeChunker(chunk_size_tokens=200, overlap_tokens=30),
            embedder=self.embedder,
            vector_store=self.vector_store,
            chunk_store=self.chunk_store,
            namespace=DEMO_NAMESPACE,
            manifest_path=self.manifest_path,
        )
        self.ingestion_report = pipeline.ingest_directory(
            self.docs_dir, event_name="Demo Corpus"
        )

        dense = DenseRetriever(
            embedder=self.embedder,
            vector_store=self.vector_store,
            chunk_store=self.chunk_store,
            namespace=DEMO_NAMESPACE,
            default_top_k=5,
        )
        bm25 = BM25Retriever.from_chunk_store(self.chunk_store, default_top_k=5)
        self.retriever = HybridRetriever(
            dense_retriever=dense,
            bm25_retriever=bm25,
            reranker=None,
            rrf_k=60,
            candidate_pool_size=10,
            default_top_k=5,
        )
        self.llm_provider = DeterministicDemoLLMProvider()
        self.answer_generator = GroundedAnswerGenerator(
            provider=self.llm_provider,
            min_evidence_chunks=1,
            min_relevance_score=0.0,
        )

        self.sql_executor = DemoReadOnlyExecutor(self.events_path)
        self.sql_tools = SQLIntelligenceTools(executor=self.sql_executor, max_rows=50)

        self.alert_repository = InMemoryAlertRepository()
        self.alert_engine = AlertEngine(
            repository=self.alert_repository,
            sql_tools=self.sql_tools,
            warning_threshold=warning_threshold,
        )
        self.initial_alert_summary = self.alert_engine.run_evaluation()

        self.orchestrator = EventOpsOrchestrator(
            sql_tools=self.sql_tools,
            retriever=self.retriever,
            answer_generator=self.answer_generator,
            alert_repository=self.alert_repository,
            alerts_db_configured=True,
        )
        logger.info(
            "Initialized isolated DEMO environment: docs=%d chunks=%d active_alerts=%d",
            self.ingestion_report.documents_processed,
            self.ingestion_report.chunks_generated,
            len(self.alert_repository.list_active()),
        )

    def reset_state(self) -> None:
        """Delete ONLY demo-owned .state directory (never touches production or user docs)."""
        if self.state_dir.exists():
            shutil.rmtree(self.state_dir)


@lru_cache
def get_demo_environment() -> DemoEnvironment:
    """Return cached singleton DemoEnvironment for the current process."""
    return DemoEnvironment()
