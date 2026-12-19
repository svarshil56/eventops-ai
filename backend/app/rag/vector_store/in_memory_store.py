"""In-memory cosine-similarity VectorStore for isolated unit tests and offline dev."""

from __future__ import annotations

import math
from typing import Any

from app.rag.models import VectorMatch


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _matches_filter(metadata: dict[str, Any], metadata_filter: dict[str, Any] | None) -> bool:
    if not metadata_filter:
        return True
    for key, condition in metadata_filter.items():
        if isinstance(condition, dict) and "$eq" in condition:
            if metadata.get(key) != condition["$eq"]:
                return False
        elif metadata.get(key) != condition:
            return False
    return True


class InMemoryVectorStore:
    """Deterministic in-memory vector store matching the VectorStore protocol."""

    def __init__(self) -> None:
        self._namespaces: dict[str, dict[str, tuple[list[float], dict[str, Any]]]] = {}

    def upsert(
        self,
        vectors: list[tuple[str, list[float], dict[str, Any]]],
        *,
        namespace: str,
    ) -> int:
        bucket = self._namespaces.setdefault(namespace, {})
        for vec_id, values, metadata in vectors:
            bucket[vec_id] = (list(values), dict(metadata))
        return len(vectors)

    def query(
        self,
        vector: list[float],
        *,
        top_k: int,
        namespace: str,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorMatch]:
        bucket = self._namespaces.get(namespace, {})
        scored: list[VectorMatch] = []
        for vec_id, (values, metadata) in bucket.items():
            if not _matches_filter(metadata, metadata_filter):
                continue
            score = _cosine_similarity(vector, values)
            scored.append(VectorMatch(id=vec_id, score=score, metadata=dict(metadata)))
        scored.sort(key=lambda m: m.score, reverse=True)
        return scored[:top_k]

    def delete_by_document_id(self, document_id: str, *, namespace: str) -> None:
        bucket = self._namespaces.get(namespace, {})
        to_delete = [
            vec_id
            for vec_id, (_, meta) in bucket.items()
            if meta.get("document_id") == document_id
        ]
        for vec_id in to_delete:
            del bucket[vec_id]

    def delete_by_ids(self, vector_ids: list[str], *, namespace: str) -> None:
        bucket = self._namespaces.get(namespace, {})
        for vec_id in vector_ids:
            bucket.pop(vec_id, None)

    def count(self, namespace: str) -> int:
        return len(self._namespaces.get(namespace, {}))

    def health_check(self) -> bool:
        return True
