"""Isolated Pinecone vector store implementation (never auto-creates/deletes indexes)."""

from __future__ import annotations

import logging
from typing import Any

from app.core.retry import retry_with_backoff
from app.rag.models import VectorMatch
from app.rag.vector_store.base import VectorStoreError

logger = logging.getLogger(__name__)


class PineconeVectorStore:
    """Pinecone adapter implementing the VectorStore protocol.

    Index provisioning MUST happen via scripts/ingestion/provision_pinecone.py.
    This class never creates, deletes, or recreates an index during runtime.
    """

    def __init__(
        self,
        api_key: str,
        index_name: str,
        expected_dimension: int | None = None,
        retry_attempts: int = 3,
        retry_base_delay_seconds: float = 0.5,
    ) -> None:
        if not api_key or not index_name:
            raise VectorStoreError("Pinecone api_key and index_name are required.")
        self._api_key = api_key
        self._index_name = index_name
        self._expected_dimension = expected_dimension
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds
        self._client: Any = None
        self._index: Any = None

    def _get_index(self) -> Any:
        if self._index is not None:
            return self._index
        try:
            from pinecone import Pinecone
        except ImportError as exc:
            raise VectorStoreError(
                "pinecone package is not installed. Install backend/requirements-rag.txt."
            ) from exc

        try:
            self._client = Pinecone(api_key=self._api_key)
            existing = {idx["name"] for idx in self._client.list_indexes()}
            if self._index_name not in existing:
                raise VectorStoreError(
                    f"Pinecone index '{self._index_name}' does not exist. "
                    "Provision it explicitly with scripts/ingestion/provision_pinecone.py."
                )
            if self._expected_dimension is not None:
                desc = self._client.describe_index(self._index_name)
                actual_dim = int(desc["dimension"])
                if actual_dim != self._expected_dimension:
                    raise VectorStoreError(
                        f"Pinecone index dimension mismatch: index has {actual_dim}, "
                        f"embedding model produces {self._expected_dimension}."
                    )
            self._index = self._client.Index(self._index_name)
            return self._index
        except VectorStoreError:
            raise
        except Exception as exc:
            logger.exception("Failed to connect to Pinecone index '%s'", self._index_name)
            raise VectorStoreError(f"Pinecone connection failed: {exc}") from exc

    def upsert(
        self,
        vectors: list[tuple[str, list[float], dict[str, Any]]],
        *,
        namespace: str,
        batch_size: int = 100,
    ) -> int:
        if not vectors:
            return 0
        index = self._get_index()
        payload = [
            {"id": vec_id, "values": values, "metadata": metadata}
            for vec_id, values, metadata in vectors
        ]
        try:
            for start in range(0, len(payload), batch_size):
                batch = payload[start : start + batch_size]
                retry_with_backoff(
                    lambda b=batch: index.upsert(vectors=b, namespace=namespace),
                    max_attempts=self._retry_attempts,
                    base_delay_seconds=self._retry_base_delay_seconds,
                    operation_name="pinecone_upsert",
                )
            return len(payload)
        except Exception as exc:
            raise VectorStoreError(f"Pinecone upsert failed: {exc}") from exc

    def query(
        self,
        vector: list[float],
        *,
        top_k: int,
        namespace: str,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorMatch]:
        index = self._get_index()
        kwargs: dict[str, Any] = {
            "vector": vector,
            "top_k": top_k,
            "namespace": namespace,
            "include_metadata": True,
        }
        if metadata_filter:
            kwargs["filter"] = metadata_filter

        try:
            response = retry_with_backoff(
                lambda: index.query(**kwargs),
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="pinecone_query",
            )
            matches = (
                response.get("matches", []) if isinstance(response, dict) else response.matches
            )
            return [
                VectorMatch(
                    id=m["id"] if isinstance(m, dict) else m.id,
                    score=float(m["score"] if isinstance(m, dict) else m.score),
                    metadata=dict(
                        (m.get("metadata") if isinstance(m, dict) else m.metadata) or {}
                    ),
                )
                for m in matches
            ]
        except Exception as exc:
            raise VectorStoreError(f"Pinecone query failed: {exc}") from exc

    def delete_by_document_id(self, document_id: str, *, namespace: str) -> None:
        index = self._get_index()
        try:
            index.delete(filter={"document_id": {"$eq": document_id}}, namespace=namespace)
        except Exception as exc:
            raise VectorStoreError(f"Pinecone delete failed: {exc}") from exc

    def delete_by_ids(self, vector_ids: list[str], *, namespace: str) -> None:
        if not vector_ids:
            return
        index = self._get_index()
        try:
            index.delete(ids=vector_ids, namespace=namespace)
        except Exception as exc:
            raise VectorStoreError(f"Pinecone delete by IDs failed: {exc}") from exc

    def health_check(self) -> bool:
        try:
            index = self._get_index()
            index.describe_index_stats()
            return True
        except VectorStoreError:
            return False
        except Exception:
            return False
