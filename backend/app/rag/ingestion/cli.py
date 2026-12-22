"""Command-line interface for SAARTHI document ingestion (Phase 2).

Usage:
    python -m app.rag.ingestion.cli --source data/documents/
    python -m app.rag.ingestion.cli --source data/documents/ --dry-run
    python -m app.rag.ingestion.cli --file data/documents/rulebooks/event.pdf --reingest
    python -m app.rag.ingestion.cli --status
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.state_store import PostgresStateStore
from app.rag.chunking.section_chunker import SectionAwareChunker
from app.rag.embeddings.base import EmbeddingError
from app.rag.ingestion.loaders import DocumentLoadError
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.models import IngestionReport
from app.rag.service import (
    _resolve_repo_path,
    build_chunk_store,
    build_embedder,
    build_vector_store,
)
from app.rag.vector_store.base import VectorStoreError
from app.rag.vector_store.in_memory_store import InMemoryVectorStore


def format_report(report: IngestionReport) -> str:
    """Format an IngestionReport into a readable CLI summary."""
    mode = "DRY RUN" if report.dry_run else "LIVE RUN"
    lines = [
        f"=== SAARTHI Document Ingestion ({mode}) ===",
        f"Documents discovered : {report.documents_discovered}",
        f"Documents processed  : {report.documents_processed}",
        f"Documents ingested   : {report.documents_ingested}",
        f"Documents skipped    : {report.documents_skipped}",
        f"Documents failed     : {report.documents_failed}",
        f"Total pages extracted: {report.pages_extracted}",
        f"Total chunks created : {report.chunks_generated}",
        f"Total embeddings gen : {report.embeddings_generated}",
        f"Total vectors upsert : {report.vectors_upserted}",
    ]
    failed = [r for r in report.results if r.status in ("failed", "empty")]
    if failed:
        lines.append("")
        lines.append("Issues:")
        for item in failed:
            lines.append(
                f"  - [{item.status}] {item.source_reference}: {item.error or 'Unknown error'}"
            )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.rag.ingestion.cli",
        description="Ingest event documents into SAARTHI vector storage.",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("data/documents"),
        help="Directory containing source documents (default: data/documents).",
    )
    parser.add_argument("--file", type=Path, help="Ingest a single specific document file.")
    parser.add_argument("--event-id", type=str, default=None, help="Optional event ID tag.")
    parser.add_argument("--event-name", type=str, default=None, help="Optional event name tag.")
    parser.add_argument(
        "--reingest",
        action="store_true",
        help="Force reprocessing even if content hash is unchanged.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Extract and chunk documents without generating embeddings or upserting vectors.",
    )
    parser.add_argument(
        "--prune-obsolete",
        action="store_true",
        help="Explicitly delete obsolete chunk IDs after new vectors are safely upserted.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Display current ingestion manifest status and exit.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = get_settings()
    configure_logging(debug=settings.app_debug)
    manifest_path = _resolve_repo_path(settings.rag_ingest_manifest_path)

    if args.status:
        if settings.state_database_url:
            manifest = PostgresStateStore(
                settings, f"manifest:{settings.active_vector_namespace}"
            ).items()
        else:
            if not manifest_path.exists():
                print(f"No ingestion manifest found at {manifest_path}.")
                return 0
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        print(f"Tracked documents in {manifest_path}: {len(manifest)}")
        for doc_id, entry in sorted(manifest.items()):
            print(
                f"  - {entry.get('document_name', doc_id)}: "
                f"status={entry.get('ingestion_status', entry.get('status'))} "
                f"chunks={entry.get('chunk_count', 0)} "
                f"obsolete={len(entry.get('obsolete_chunk_ids', []))}"
            )
        return 0

    embedder = build_embedder(settings)
    if args.dry_run:
        vector_store = InMemoryVectorStore()
    else:
        try:
            vector_store = build_vector_store(settings)
        except VectorStoreError as exc:
            print(f"Configuration error: {exc}", file=sys.stderr)
            return 2

    pipeline = IngestionPipeline(
        chunker=SectionAwareChunker(
            chunk_size_tokens=settings.rag_chunk_size_tokens,
            overlap_tokens=settings.rag_chunk_overlap_tokens,
        ),
        embedder=embedder,
        vector_store=vector_store,
        chunk_store=build_chunk_store(settings),
        namespace=settings.active_vector_namespace,
        manifest_path=manifest_path,
        manifest_store=(
            PostgresStateStore(settings, f"manifest:{settings.active_vector_namespace}")
            if settings.state_database_url
            else None
        ),
    )

    try:
        if args.file:
            input_root = args.source if args.source in args.file.parents else args.file.parent
            report = pipeline.ingest_file(
                args.file,
                input_root=input_root,
                event_id=args.event_id,
                event_name=args.event_name,
                force=args.reingest,
                dry_run=args.dry_run,
                prune_obsolete=args.prune_obsolete,
            )
        else:
            report = pipeline.ingest_directory(
                args.source,
                event_id=args.event_id,
                event_name=args.event_name,
                force=args.reingest,
                dry_run=args.dry_run,
                prune_obsolete=args.prune_obsolete,
            )
    except (DocumentLoadError, EmbeddingError, VectorStoreError) as exc:
        print(f"Ingestion failed: {exc}", file=sys.stderr)
        return 1

    print(format_report(report))
    return 0 if report.documents_failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
