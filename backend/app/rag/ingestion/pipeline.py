"""Idempotent RAG document ingestion pipeline (Phase 2)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.embeddings.base import Embedder, EmbeddingError
from app.rag.ingestion.loaders import SUPPORTED_EXTENSIONS, DocumentLoadError, load_document
from app.rag.models import DocumentIngestionStatus, IngestionReport
from app.rag.vector_store.base import VectorStore, VectorStoreError
from app.rag.vector_store.chunk_store import LocalChunkStore

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Orchestrates document loading, chunking, embedding, and idempotent vector upsert."""

    def __init__(
        self,
        *,
        chunker: FixedSizeChunker,
        embedder: Embedder,
        vector_store: VectorStore,
        chunk_store: LocalChunkStore,
        namespace: str,
        manifest_path: Path,
    ) -> None:
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store
        self._chunk_store = chunk_store
        self._namespace = namespace
        self._manifest_path = manifest_path

    def _load_manifest(self) -> dict[str, dict[str, Any]]:
        if not self._manifest_path.exists():
            return {}
        return json.loads(self._manifest_path.read_text(encoding="utf-8"))

    def _save_manifest(self, manifest: dict[str, dict[str, Any]]) -> None:
        self._manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self._manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def ingest_directory(
        self,
        input_dir: Path,
        *,
        event_id: str | None = None,
        event_name: str | None = None,
        force: bool = False,
    ) -> IngestionReport:
        """Ingest all supported documents under input_dir idempotently."""
        report = IngestionReport()
        if not input_dir.exists():
            raise DocumentLoadError(f"Input directory does not exist: {input_dir}")

        manifest = self._load_manifest()
        files = sorted(
            path
            for path in input_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        for file_path in files:
            report.documents_processed += 1
            rel_ref = file_path.relative_to(input_dir).as_posix()
            try:
                document = load_document(
                    file_path,
                    input_root=input_dir,
                    event_id=event_id,
                    event_name=event_name,
                )
            except DocumentLoadError as exc:
                report.documents_failed += 1
                report.results.append(
                    DocumentIngestionStatus(
                        document_id=rel_ref,
                        document_name=file_path.name,
                        source_reference=rel_ref,
                        content_hash="",
                        status="failed",
                        error=str(exc),
                    )
                )
                continue

            previous = manifest.get(document.document_id)
            if (
                not force
                and previous
                and previous.get("content_hash") == document.content_hash
                and previous.get("status") == "ingested"
            ):
                report.documents_skipped += 1
                report.results.append(
                    DocumentIngestionStatus(
                        document_id=document.document_id,
                        document_name=document.document_name,
                        source_reference=document.source_reference,
                        content_hash=document.content_hash,
                        status="skipped_unchanged",
                        chunk_count=int(previous.get("chunk_count", 0)),
                    )
                )
                continue

            chunks = self._chunker.chunk_document(document)
            if not chunks:
                report.documents_failed += 1
                status = DocumentIngestionStatus(
                    document_id=document.document_id,
                    document_name=document.document_name,
                    source_reference=document.source_reference,
                    content_hash=document.content_hash,
                    status="empty",
                    error="No extractable text found in document.",
                )
                report.results.append(status)
                manifest[document.document_id] = {
                    "document_name": document.document_name,
                    "source_reference": document.source_reference,
                    "content_hash": document.content_hash,
                    "status": "empty",
                    "chunk_count": 0,
                }
                continue

            try:
                embeddings = self._embedder.embed_documents([c.text for c in chunks])
                # If reprocessing a modified document, clear old vectors/chunks first.
                if previous and previous.get("content_hash") != document.content_hash:
                    self._vector_store.delete_by_document_id(
                        document.document_id, namespace=self._namespace
                    )
                    self._chunk_store.delete_by_document_id(document.document_id)

                vectors = [
                    (chunk.chunk_id, embedding, chunk.to_pinecone_metadata())
                    for chunk, embedding in zip(chunks, embeddings, strict=True)
                ]
                upserted = self._vector_store.upsert(vectors, namespace=self._namespace)
                self._chunk_store.put_many(chunks)

                report.documents_ingested += 1
                report.chunks_generated += len(chunks)
                report.vectors_upserted += upserted
                report.results.append(
                    DocumentIngestionStatus(
                        document_id=document.document_id,
                        document_name=document.document_name,
                        source_reference=document.source_reference,
                        content_hash=document.content_hash,
                        status="ingested",
                        chunk_count=len(chunks),
                    )
                )
                manifest[document.document_id] = {
                    "document_name": document.document_name,
                    "source_reference": document.source_reference,
                    "content_hash": document.content_hash,
                    "status": "ingested",
                    "chunk_count": len(chunks),
                }
            except (EmbeddingError, VectorStoreError) as exc:
                logger.error("Ingestion failed for '%s': %s", document.source_reference, exc)
                report.documents_failed += 1
                report.results.append(
                    DocumentIngestionStatus(
                        document_id=document.document_id,
                        document_name=document.document_name,
                        source_reference=document.source_reference,
                        content_hash=document.content_hash,
                        status="failed",
                        error=str(exc),
                    )
                )
                manifest[document.document_id] = {
                    "document_name": document.document_name,
                    "source_reference": document.source_reference,
                    "content_hash": document.content_hash,
                    "status": "failed",
                    "error": str(exc),
                    "chunk_count": 0,
                }

        self._save_manifest(manifest)
        return report
