"""Unit tests for ingestion idempotency, embeddings contract, and dense retrieval."""

import math
from pathlib import Path

from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.vector_store.chunk_store import LocalChunkStore
from app.rag.vector_store.in_memory_store import InMemoryVectorStore


class KeywordFakeEmbedder:
    """Deterministic 4D normalized fake embedder for offline unit tests."""

    model_name = "fake-4d-embedder"
    dimension = 4

    _KEYWORDS = ("team", "registration", "campus", "delay")

    def _encode_one(self, text: str) -> list[float]:
        lowered = text.lower()
        vec = [float(lowered.count(kw)) for kw in self._KEYWORDS]
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return [0.25, 0.25, 0.25, 0.25]
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        return self._encode_one(query)

    def is_available(self) -> bool:
        return True


def test_idempotent_ingestion_and_filtered_retrieval(tmp_path: Path) -> None:
    docs_dir = tmp_path / "documents"
    rulebooks = docs_dir / "rulebooks"
    faqs = docs_dir / "faqs"
    rulebooks.mkdir(parents=True)
    faqs.mkdir(parents=True)

    (rulebooks / "event_a.md").write_text(
        "Maximum team size is four members. Team lead must submit ID.", encoding="utf-8"
    )
    (faqs / "campus_faq.md").write_text(
        "Campus entry closes at 10 PM. Bring campus entry pass.", encoding="utf-8"
    )

    store = InMemoryVectorStore()
    chunk_store = LocalChunkStore(tmp_path / "chunks.json")
    manifest_path = tmp_path / "manifest.json"
    embedder = KeywordFakeEmbedder()

    pipeline = IngestionPipeline(
        chunker=FixedSizeChunker(chunk_size_tokens=100, overlap_tokens=10),
        embedder=embedder,
        vector_store=store,
        chunk_store=chunk_store,
        namespace="test-ns",
        manifest_path=manifest_path,
    )

    # First run ingests both documents.
    first = pipeline.ingest_directory(docs_dir, event_id="evt-a", event_name="Event A")
    assert first.documents_processed == 2
    assert first.documents_ingested == 2
    assert first.documents_failed == 0
    assert first.vectors_upserted == 2
    assert store.count("test-ns") == 2

    # Second run skips unchanged documents (idempotency).
    second = pipeline.ingest_directory(docs_dir, event_id="evt-a", event_name="Event A")
    assert second.documents_ingested == 0
    assert second.documents_skipped == 2
    assert store.count("test-ns") == 2

    retriever = DenseRetriever(
        embedder=embedder,
        vector_store=store,
        chunk_store=chunk_store,
        namespace="test-ns",
        default_top_k=5,
    )

    # Unfiltered query ranks team rulebook first.
    results = retriever.search("What is the maximum team size?")
    assert len(results) == 2
    assert results[0].document_name == "event_a.md"
    assert results[0].event_id == "evt-a"
    assert "Maximum team size" in results[0].text

    # Document-type filter restricts results cleanly.
    faq_only = retriever.search("campus entry", document_type="faq")
    assert len(faq_only) == 1
    assert faq_only[0].document_name == "campus_faq.md"

    # Non-matching event_id filter returns empty list.
    assert retriever.search("team size", event_id="evt-nonexistent") == []


def test_modified_document_reingestion_replaces_stale_vectors(tmp_path: Path) -> None:
    docs_dir = tmp_path / "documents"
    rulebooks = docs_dir / "rulebooks"
    rulebooks.mkdir(parents=True)
    doc = rulebooks / "policy.md"
    doc.write_text("Original team limit is four.", encoding="utf-8")

    store = InMemoryVectorStore()
    chunk_store = LocalChunkStore(tmp_path / "chunks.json")
    manifest_path = tmp_path / "manifest.json"
    embedder = KeywordFakeEmbedder()

    pipeline = IngestionPipeline(
        chunker=FixedSizeChunker(chunk_size_tokens=100, overlap_tokens=10),
        embedder=embedder,
        vector_store=store,
        chunk_store=chunk_store,
        namespace="test-ns",
        manifest_path=manifest_path,
    )

    first = pipeline.ingest_directory(docs_dir, event_id="evt-b")
    assert first.documents_ingested == 1
    assert store.count("test-ns") == 1

    # Modify document content with prune_obsolete=True to cleanly drop obsolete chunk ID.
    doc.write_text("Updated team limit is six members.", encoding="utf-8")
    second = pipeline.ingest_directory(docs_dir, event_id="evt-b", prune_obsolete=True)
    assert second.documents_ingested == 1
    assert store.count("test-ns") == 1

    retriever = DenseRetriever(
        embedder=embedder,
        vector_store=store,
        chunk_store=chunk_store,
        namespace="test-ns",
    )
    results = retriever.search("team limit")
    assert len(results) == 1
    assert "six members" in results[0].text


def test_safe_replacement_records_obsolete_without_deleting_by_default(tmp_path: Path) -> None:
    docs_dir = tmp_path / "documents"
    rulebooks = docs_dir / "rulebooks"
    rulebooks.mkdir(parents=True)
    doc = rulebooks / "policy.md"
    doc.write_text("Version one content for event.", encoding="utf-8")

    store = InMemoryVectorStore()
    chunk_store = LocalChunkStore(tmp_path / "chunks.json")
    manifest_path = tmp_path / "manifest.json"
    embedder = KeywordFakeEmbedder()

    pipeline = IngestionPipeline(
        chunker=FixedSizeChunker(chunk_size_tokens=100, overlap_tokens=10),
        embedder=embedder,
        vector_store=store,
        chunk_store=chunk_store,
        namespace="test-ns",
        manifest_path=manifest_path,
    )

    pipeline.ingest_directory(docs_dir)
    assert store.count("test-ns") == 1

    doc.write_text("Version two content for event.", encoding="utf-8")
    second = pipeline.ingest_directory(docs_dir, prune_obsolete=False)
    assert second.documents_ingested == 1
    # Upsert-first without pruning keeps old vector until explicitly pruned.
    assert store.count("test-ns") == 2
    assert len(second.results[0].obsolete_chunk_ids) == 1
