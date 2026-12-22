"""Idempotent, version-aware RAG document ingestion pipeline (Phase 2)."""

from __future__ import annotations

import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.state_store import PostgresStateStore
from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.embeddings.base import Embedder, EmbeddingError
from app.rag.ingestion.loaders import SUPPORTED_EXTENSIONS, DocumentLoadError, load_document
from app.rag.models import DocumentIngestionStatus, IngestionReport
from app.rag.vector_store.base import VectorStore, VectorStoreError
from app.rag.vector_store.chunk_store import LocalChunkStore

logger = logging.getLogger(__name__)

PROCESSING_VERSION = "3.1.0"


class IngestionPipeline:
    """Orchestrates loading, chunking, embedding, versioning, and safe vector upsert.

    Replacement strategy (fail-safe / upsert-first):
    1. Generate new chunks and embeddings before touching existing vectors.
    2. Upsert new vectors and persist new chunk text.
    3. Compute obsolete chunk IDs from the previous version's manifest entry.
    4. Only delete obsolete chunk IDs when `prune_obsolete=True`; otherwise record
       them in the manifest so no destructive deletion happens automatically.
    """

    def __init__(
        self,
        *,
        chunker: FixedSizeChunker,
        embedder: Embedder,
        vector_store: VectorStore,
        chunk_store: LocalChunkStore,
        namespace: str,
        manifest_path: Path,
        manifest_store: PostgresStateStore | None = None,
        processing_version: str = PROCESSING_VERSION,
    ) -> None:
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store
        self._chunk_store = chunk_store
        self._namespace = namespace
        self._manifest_path = manifest_path
        self._manifest_store = manifest_store
        self._manifest_snapshot: dict[str, dict[str, Any]] = {}
        self._processing_version = processing_version

    def _chunking_profile(self) -> dict[str, str | int]:
        return {
            "strategy": type(self._chunker).__name__,
            "size": self._chunker.chunk_size_tokens,
            "overlap": self._chunker.overlap_tokens,
        }

    def load_manifest(self) -> dict[str, dict[str, Any]]:
        if self._manifest_store is not None:
            manifest = self._manifest_store.items()
            self._manifest_snapshot = dict(manifest)
            return manifest
        if not self._manifest_path.exists():
            return {}
        return json.loads(self._manifest_path.read_text(encoding="utf-8"))

    def _save_manifest(self, manifest: dict[str, dict[str, Any]]) -> None:
        if self._manifest_store is not None:
            changed = {k: v for k, v in manifest.items() if self._manifest_snapshot.get(k) != v}
            if changed:
                self._manifest_store.put_many(changed)
            return
        self._manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self._manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _process_single_file(
        self,
        file_path: Path,
        *,
        input_root: Path,
        manifest: dict[str, dict[str, Any]],
        event_id: str | None = None,
        event_name: str | None = None,
        force: bool = False,
        dry_run: bool = False,
        prune_obsolete: bool = False,
    ) -> DocumentIngestionStatus:
        rel_ref = file_path.relative_to(input_root).as_posix()
        now_iso = datetime.now(UTC).isoformat()

        try:
            document = load_document(
                file_path,
                input_root=input_root,
                event_id=event_id,
                event_name=event_name,
            )
        except DocumentLoadError as exc:
            logger.error("Document extraction failed [extraction_error] for '%s': %s", rel_ref, exc)
            return DocumentIngestionStatus(
                document_id=rel_ref,
                document_name=file_path.name,
                source_reference=rel_ref,
                content_hash="",
                status="failed",
                error=str(exc),
                error_category="extraction_error",
            )

        previous = manifest.get(document.document_id)
        prev_status = previous.get("ingestion_status") or previous.get("status") if previous else ""
        unchanged = bool(
            previous
            and previous.get("content_hash") == document.content_hash
            and prev_status == "ingested"
            and previous.get("embedding_model", self._embedder.model_name)
            == self._embedder.model_name
            and previous.get("processing_version") == self._processing_version
            and previous.get("chunking_profile") == self._chunking_profile()
        )
        if not force and unchanged:
            return DocumentIngestionStatus(
                document_id=document.document_id,
                document_name=document.document_name,
                source_reference=document.source_reference,
                content_hash=document.content_hash,
                status="skipped_unchanged",
                pages_extracted=len(document.pages),
                chunk_count=int(previous.get("chunk_count", 0)) if previous else 0,
            )

        chunks = self._chunker.chunk_document(document)
        if not chunks:
            manifest_entry = {
                "document_id": document.document_id,
                "document_name": document.document_name,
                "source_reference": document.source_reference,
                "content_hash": document.content_hash,
                "last_processed_at": now_iso,
                "ingestion_status": "empty",
                "chunk_count": 0,
                "embedding_model": self._embedder.model_name,
                "processing_version": self._processing_version,
                "chunking_profile": self._chunking_profile(),
                "chunk_ids": [],
                "obsolete_chunk_ids": [],
            }
            if not dry_run:
                manifest[document.document_id] = manifest_entry
            return DocumentIngestionStatus(
                document_id=document.document_id,
                document_name=document.document_name,
                source_reference=document.source_reference,
                content_hash=document.content_hash,
                status="empty",
                pages_extracted=len(document.pages),
                error="No extractable text found in document.",
                error_category="empty_document",
            )

        if dry_run:
            return DocumentIngestionStatus(
                document_id=document.document_id,
                document_name=document.document_name,
                source_reference=document.source_reference,
                content_hash=document.content_hash,
                status="dry_run",
                pages_extracted=len(document.pages),
                chunk_count=len(chunks),
            )

        try:
            embed_start = time.perf_counter()
            embeddings = self._embedder.embed_documents([c.embedding_text for c in chunks])
            embed_ms = round((time.perf_counter() - embed_start) * 1000, 2)

            vectors = [
                (chunk.chunk_id, embedding, chunk.to_pinecone_metadata())
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ]

            upsert_start = time.perf_counter()
            upserted = self._vector_store.upsert(vectors, namespace=self._namespace)
            upsert_ms = round((time.perf_counter() - upsert_start) * 1000, 2)
            self._chunk_store.put_many(chunks)

            new_ids = [c.chunk_id for c in chunks]
            prev_ids = set(previous.get("chunk_ids", [])) if previous else set()
            obsolete_ids = sorted(prev_ids - set(new_ids))

            if prune_obsolete and obsolete_ids:
                self._vector_store.delete_by_ids(obsolete_ids, namespace=self._namespace)
                self._chunk_store.delete_by_ids(obsolete_ids)
                remaining_obsolete: list[str] = []
            else:
                remaining_obsolete = obsolete_ids

            manifest[document.document_id] = {
                "document_id": document.document_id,
                "document_name": document.document_name,
                "source_reference": document.source_reference,
                "content_hash": document.content_hash,
                "last_processed_at": now_iso,
                "ingestion_status": "ingested",
                "chunk_count": len(chunks),
                "embedding_model": self._embedder.model_name,
                "processing_version": self._processing_version,
                "chunking_profile": self._chunking_profile(),
                "chunk_ids": new_ids,
                "obsolete_chunk_ids": remaining_obsolete,
            }
            logger.info(
                "Ingested '%s': pages=%d chunks=%d embed_ms=%.2f upsert_ms=%.2f obsolete=%d",
                document.source_reference,
                len(document.pages),
                len(chunks),
                embed_ms,
                upsert_ms,
                len(obsolete_ids),
            )
            return DocumentIngestionStatus(
                document_id=document.document_id,
                document_name=document.document_name,
                source_reference=document.source_reference,
                content_hash=document.content_hash,
                status="ingested",
                pages_extracted=len(document.pages),
                chunk_count=len(chunks),
                embeddings_generated=len(embeddings),
                vectors_upserted=upserted,
                obsolete_chunk_ids=remaining_obsolete,
            )
        except (EmbeddingError, VectorStoreError) as exc:
            category = (
                "embedding_error" if isinstance(exc, EmbeddingError) else "vector_store_error"
            )
            logger.error("Ingestion failed [%s] for '%s': %s", category, rel_ref, exc)
            manifest[document.document_id] = {
                "document_id": document.document_id,
                "document_name": document.document_name,
                "source_reference": document.source_reference,
                "content_hash": document.content_hash,
                "last_processed_at": now_iso,
                "ingestion_status": "failed",
                "chunk_count": 0,
                "embedding_model": self._embedder.model_name,
                "processing_version": self._processing_version,
                "chunking_profile": self._chunking_profile(),
                "chunk_ids": previous.get("chunk_ids", []) if previous else [],
                "obsolete_chunk_ids": [],
                "error": str(exc),
                "error_category": category,
            }
            return DocumentIngestionStatus(
                document_id=document.document_id,
                document_name=document.document_name,
                source_reference=document.source_reference,
                content_hash=document.content_hash,
                status="failed",
                pages_extracted=len(document.pages),
                error=str(exc),
                error_category=category,
            )

    def _accumulate(self, report: IngestionReport, status: DocumentIngestionStatus) -> None:
        report.documents_processed += 1
        report.pages_extracted += status.pages_extracted
        report.chunks_generated += status.chunk_count
        report.embeddings_generated += status.embeddings_generated
        report.vectors_upserted += status.vectors_upserted
        report.results.append(status)

        if status.status in ("ingested", "dry_run"):
            report.documents_ingested += 1
        elif status.status == "skipped_unchanged":
            report.documents_skipped += 1
        else:
            report.documents_failed += 1

    def ingest_file(
        self,
        file_path: Path,
        *,
        input_root: Path | None = None,
        event_id: str | None = None,
        event_name: str | None = None,
        force: bool = False,
        dry_run: bool = False,
        prune_obsolete: bool = False,
    ) -> IngestionReport:
        """Ingest or re-ingest a single document file."""
        root = input_root or file_path.parent
        manifest = self.load_manifest()
        report = IngestionReport(documents_discovered=1, dry_run=dry_run)
        status = self._process_single_file(
            file_path,
            input_root=root,
            manifest=manifest,
            event_id=event_id,
            event_name=event_name,
            force=force,
            dry_run=dry_run,
            prune_obsolete=prune_obsolete,
        )
        self._accumulate(report, status)
        if not dry_run:
            self._save_manifest(manifest)
        return report

    def ingest_directory(
        self,
        input_dir: Path,
        *,
        event_id: str | None = None,
        event_name: str | None = None,
        force: bool = False,
        dry_run: bool = False,
        prune_obsolete: bool = False,
    ) -> IngestionReport:
        """Ingest all supported documents under input_dir idempotently."""
        if not input_dir.exists():
            raise DocumentLoadError(f"Input directory does not exist: {input_dir}")

        files = sorted(
            path
            for path in input_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        report = IngestionReport(documents_discovered=len(files), dry_run=dry_run)
        manifest = self.load_manifest()
        started = time.perf_counter()
        logger.info(
            "Starting ingestion run: source='%s' discovered=%d dry_run=%s force=%s",
            input_dir,
            len(files),
            dry_run,
            force,
        )

        for file_path in files:
            status = self._process_single_file(
                file_path,
                input_root=input_dir,
                manifest=manifest,
                event_id=event_id,
                event_name=event_name,
                force=force,
                dry_run=dry_run,
                prune_obsolete=prune_obsolete,
            )
            self._accumulate(report, status)

        if not dry_run:
            self._save_manifest(manifest)

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "Completed ingestion run: processed=%d ingested=%d skipped=%d failed=%d "
            "chunks=%d vectors=%d elapsed_ms=%.2f",
            report.documents_processed,
            report.documents_ingested,
            report.documents_skipped,
            report.documents_failed,
            report.chunks_generated,
            report.vectors_upserted,
            elapsed_ms,
        )
        return report
