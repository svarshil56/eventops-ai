"""Shared chunk text store used by deployed retrieval and ingestion."""

from dataclasses import asdict
from typing import Any

from app.core.config import Settings
from app.core.state_store import PostgresStateStore
from app.rag.models import ChunkRecord
from app.rag.vector_store.chunk_store import LocalChunkStore


class PostgresChunkStore(LocalChunkStore):
    def __init__(self, settings: Settings) -> None:
        self._store = PostgresStateStore(settings, f"chunks:{settings.active_vector_namespace}")

    def put_many(self, chunks: list[ChunkRecord]) -> None:
        self._store.put_many({chunk.chunk_id: asdict(chunk) for chunk in chunks})

    def get(self, chunk_id: str) -> dict[str, Any] | None:
        return self._store.get(chunk_id)

    def get_many(self, chunk_ids: list[str]) -> dict[str, dict[str, Any]]:
        if not chunk_ids:
            return {}
        with self._store.connect() as conn:
            rows = conn.execute(
                "SELECT key,payload FROM saarthi_state WHERE scope=%s AND key=ANY(%s)",
                (self._store.scope, chunk_ids),
            ).fetchall()
        return dict(rows)

    def all_records(self) -> list[dict[str, Any]]:
        return list(self._store.items().values())

    def delete_by_document_id(self, document_id: str) -> None:
        self._store.delete_document(document_id)

    def delete_by_ids(self, chunk_ids: list[str]) -> None:
        self._store.delete(chunk_ids)
