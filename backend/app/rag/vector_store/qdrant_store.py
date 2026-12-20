"""Qdrant vector store implementation matching the EventOps AI VectorStore protocol."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.core.retry import retry_with_backoff
from app.rag.models import VectorMatch
from app.rag.vector_store.base import VectorStoreError

logger = logging.getLogger(__name__)

_NAMESPACE_FIELD = "_namespace"


def deterministic_point_id(vec_id: str, namespace: str) -> str:
    """Map an arbitrary string chunk ID into a stable UUIDv5 accepted by Qdrant."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"eventops:{namespace}:{vec_id}"))


def _build_qdrant_filter(
    namespace: str,
    metadata_filter: dict[str, Any] | None = None,
) -> Any:
    """Translate EventOps metadata filter dicts into a Qdrant Filter object."""
    from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue

    must: list[Any] = [FieldCondition(key=_NAMESPACE_FIELD, match=MatchValue(value=namespace))]

    def _add_condition(key: str, val: Any) -> None:
        if isinstance(val, dict):
            if "$eq" in val:
                must.append(FieldCondition(key=key, match=MatchValue(value=val["$eq"])))
            elif "$in" in val and isinstance(val["$in"], list):
                must.append(FieldCondition(key=key, match=MatchAny(any=val["$in"])))
            else:
                raise VectorStoreError(f"Unsupported filter operator for key '{key}': {val}")
        else:
            must.append(FieldCondition(key=key, match=MatchValue(value=val)))

    if metadata_filter:
        for key, val in metadata_filter.items():
            if key == "$and" and isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        for sub_k, sub_v in item.items():
                            _add_condition(sub_k, sub_v)
            else:
                _add_condition(key, val)

    return Filter(must=must)


class QdrantVectorStore:
    """Qdrant Cloud or self-hosted adapter implementing the VectorStore protocol.

    Maps string chunk IDs deterministically to UUIDv5 point IDs while preserving
    the original `chunk_id` inside point payload metadata.
    """

    def __init__(
        self,
        url: str,
        collection_name: str,
        api_key: str | None = None,
        expected_dimension: int | None = None,
        retry_attempts: int = 3,
        retry_base_delay_seconds: float = 0.5,
        timeout_seconds: float = 15.0,
        client: Any | None = None,
    ) -> None:
        if not url or not collection_name:
            raise VectorStoreError("Qdrant url and collection_name are required.")
        self._url = url.strip()
        self._collection_name = collection_name.strip()
        self._api_key = api_key.strip() if api_key else None
        self._expected_dimension = expected_dimension
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds
        self._timeout_seconds = timeout_seconds
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from qdrant_client import QdrantClient
        except ImportError as exc:
            raise VectorStoreError(
                "qdrant-client package is not installed. Run pip install qdrant-client."
            ) from exc

        try:
            self._client = QdrantClient(
                url=self._url,
                api_key=self._api_key,
                timeout=self._timeout_seconds,
            )
            return self._client
        except Exception as exc:
            logger.exception("Failed to initialize Qdrant client for '%s'", self._collection_name)
            raise VectorStoreError(f"Qdrant connection failed: {exc}") from exc

    def ensure_collection(self, dimension: int) -> None:
        """Explicitly create the collection only when absent (never deletes/recreates)."""
        from qdrant_client.models import Distance, PayloadSchemaType, VectorParams

        client = self._get_client()
        if client.collection_exists(self._collection_name):
            info = client.get_collection(self._collection_name)
            actual = getattr(getattr(info.config.params, "vectors", None), "size", None)
            if actual is not None and int(actual) != dimension:
                raise VectorStoreError(
                    f"Qdrant collection '{self._collection_name}' dimension mismatch: "
                    f"collection has {actual}, embedding model produces {dimension}."
                )
            return

        client.create_collection(
            collection_name=self._collection_name,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )
        for field in (_NAMESPACE_FIELD, "document_id", "event_id", "document_type"):
            try:
                client.create_payload_index(
                    collection_name=self._collection_name,
                    field_name=field,
                    field_schema=PayloadSchemaType.KEYWORD,
                )
            except Exception:  # noqa: BLE001 — optional optimization index
                logger.debug("Payload index creation skipped for field '%s'", field)

    def _verify_collection(self) -> Any:
        client = self._get_client()
        try:
            if not client.collection_exists(self._collection_name):
                raise VectorStoreError(
                    f"Qdrant collection '{self._collection_name}' does not exist. "
                    "Create it explicitly before ingestion or querying."
                )
            if self._expected_dimension is not None:
                info = client.get_collection(self._collection_name)
                actual = getattr(getattr(info.config.params, "vectors", None), "size", None)
                if actual is not None and int(actual) != self._expected_dimension:
                    raise VectorStoreError(
                        f"Qdrant collection dimension mismatch: collection has {actual}, "
                        f"embedding model produces {self._expected_dimension}."
                    )
            return client
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(f"Qdrant collection verification failed: {exc}") from exc

    def upsert(
        self,
        vectors: list[tuple[str, list[float], dict[str, Any]]],
        *,
        namespace: str,
        batch_size: int = 100,
    ) -> int:
        if not vectors:
            return 0
        from qdrant_client.models import PointStruct

        client = self._verify_collection()
        points = [
            PointStruct(
                id=deterministic_point_id(vec_id, namespace),
                vector=values,
                payload={
                    **metadata,
                    "chunk_id": vec_id,
                    _NAMESPACE_FIELD: namespace,
                },
            )
            for vec_id, values, metadata in vectors
        ]
        try:
            for start in range(0, len(points), batch_size):
                batch = points[start : start + batch_size]
                retry_with_backoff(
                    lambda b=batch: client.upsert(
                        collection_name=self._collection_name,
                        points=b,
                        wait=True,
                    ),
                    max_attempts=self._retry_attempts,
                    base_delay_seconds=self._retry_base_delay_seconds,
                    operation_name="qdrant_upsert",
                )
            return len(points)
        except Exception as exc:
            raise VectorStoreError(f"Qdrant upsert failed: {exc}") from exc

    def query(
        self,
        vector: list[float],
        *,
        top_k: int,
        namespace: str,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorMatch]:
        client = self._verify_collection()
        qfilter = _build_qdrant_filter(namespace, metadata_filter)
        try:
            response = retry_with_backoff(
                lambda: client.query_points(
                    collection_name=self._collection_name,
                    query=vector,
                    query_filter=qfilter,
                    limit=top_k,
                    with_payload=True,
                ),
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="qdrant_query",
            )
            points = response.points if hasattr(response, "points") else response
            results: list[VectorMatch] = []
            for p in points:
                payload = dict(getattr(p, "payload", None) or {})
                logical_id = str(payload.pop("chunk_id", getattr(p, "id", "")))
                payload.pop(_NAMESPACE_FIELD, None)
                results.append(
                    VectorMatch(
                        id=logical_id,
                        score=float(getattr(p, "score", 0.0)),
                        metadata=payload,
                    )
                )
            return results
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(f"Qdrant query failed: {exc}") from exc

    def delete_by_document_id(self, document_id: str, *, namespace: str) -> None:
        from qdrant_client.models import FilterSelector

        client = self._verify_collection()
        qfilter = _build_qdrant_filter(namespace, {"document_id": document_id})
        try:
            client.delete(
                collection_name=self._collection_name,
                points_selector=FilterSelector(filter=qfilter),
                wait=True,
            )
        except Exception as exc:
            raise VectorStoreError(f"Qdrant delete by document_id failed: {exc}") from exc

    def delete_by_ids(self, vector_ids: list[str], *, namespace: str) -> None:
        if not vector_ids:
            return
        from qdrant_client.models import PointIdsList

        client = self._verify_collection()
        point_ids = [deterministic_point_id(vid, namespace) for vid in vector_ids]
        try:
            client.delete(
                collection_name=self._collection_name,
                points_selector=PointIdsList(points=point_ids),
                wait=True,
            )
        except Exception as exc:
            raise VectorStoreError(f"Qdrant delete by IDs failed: {exc}") from exc

    def health_check(self) -> bool:
        try:
            self._verify_collection()
            return True
        except VectorStoreError:
            return False
        except Exception:
            return False
