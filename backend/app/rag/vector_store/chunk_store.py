"""Backend-managed JSON chunk text store keeping Pinecone metadata lightweight."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.rag.models import ChunkRecord


class LocalChunkStore:
    """Stores full chunk text keyed by deterministic chunk_id on local disk."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._records: dict[str, dict[str, Any]] = {}
        if self._path.exists():
            self._records = json.loads(self._path.read_text(encoding="utf-8"))

    def put_many(self, chunks: list[ChunkRecord]) -> None:
        for chunk in chunks:
            self._records[chunk.chunk_id] = {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "document_name": chunk.document_name,
                "document_type": chunk.document_type,
                "chunk_index": chunk.chunk_index,
                "page_number": chunk.page_number,
                "page_end": chunk.page_end,
                "text": chunk.text,
                "token_count": chunk.token_count,
                "source_reference": chunk.source_reference,
                "event_id": chunk.event_id,
                "event_name": chunk.event_name,
                "section_path": chunk.section_path,
            }
        self._save()

    def get(self, chunk_id: str) -> dict[str, Any] | None:
        return self._records.get(chunk_id)

    def get_many(self, chunk_ids: list[str]) -> dict[str, dict[str, Any]]:
        return {key: self._records[key] for key in chunk_ids if key in self._records}

    def all_records(self) -> list[dict[str, Any]]:
        """Return all stored chunk records in deterministic chunk_id order."""
        return [self._records[cid] for cid in sorted(self._records)]

    def delete_by_document_id(self, document_id: str) -> None:
        self._records = {
            cid: rec for cid, rec in self._records.items() if rec.get("document_id") != document_id
        }
        self._save()

    def delete_by_ids(self, chunk_ids: list[str]) -> None:
        if not chunk_ids:
            return
        to_remove = set(chunk_ids)
        self._records = {cid: rec for cid, rec in self._records.items() if cid not in to_remove}
        self._save()

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(self._records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
