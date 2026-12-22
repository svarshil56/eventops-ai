"""Google Gemini REST embedding adapter implementing the SAARTHI Embedder protocol."""

from __future__ import annotations

import logging
import math

import httpx

from app.core.retry import retry_with_backoff
from app.rag.embeddings.base import EmbeddingError

logger = logging.getLogger(__name__)

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0.0:
        return vec
    return [x / norm for x in vec]


class GeminiEmbedder:
    """Calls Gemini `batchEmbedContents` / `embedContent` REST endpoints using httpx.

    Requires zero extra SDK dependencies and matches Qdrant's 3072-dim Cosine
    collection created for `gemini-embedding-001`.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-embedding-001",
        expected_dimension: int = 3072,
        normalize_embeddings: bool = True,
        timeout_seconds: float = 30.0,
        retry_attempts: int = 3,
        retry_base_delay_seconds: float = 0.5,
    ) -> None:
        if not api_key or not api_key.strip():
            raise EmbeddingError("GEMINI_API_KEY is required for GeminiEmbedder.")
        self._api_key = api_key.strip()
        self._model_name = model_name.strip()
        self._dimension = expected_dimension
        self._normalize = normalize_embeddings
        self._timeout = timeout_seconds
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    def _embed_batch(self, texts: list[str], task_type: str) -> list[list[float]]:
        url = f"{_BASE_URL}/models/{self._model_name}:batchEmbedContents"
        payload = {
            "requests": [
                {
                    "model": f"models/{self._model_name}",
                    "content": {"parts": [{"text": text}]},
                    "taskType": task_type,
                }
                for text in texts
            ]
        }

        def _call() -> dict:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(url, headers={"x-goog-api-key": self._api_key}, json=payload)
                resp.raise_for_status()
                return resp.json()

        try:
            data = retry_with_backoff(
                _call,
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="gemini_batch_embed",
            )
        except Exception as exc:
            raise EmbeddingError(f"Gemini embedding request failed: {type(exc).__name__}") from exc

        embeddings = data.get("embeddings", [])
        if len(embeddings) != len(texts):
            raise EmbeddingError(
                f"Gemini returned {len(embeddings)} embeddings for {len(texts)} inputs."
            )

        vectors: list[list[float]] = []
        for item in embeddings:
            values = [float(v) for v in item.get("values", [])]
            if len(values) != self._dimension:
                raise EmbeddingError(
                    f"Gemini embedding dimension mismatch: expected {self._dimension}, "
                    f"got {len(values)}."
                )
            vectors.append(_l2_normalize(values) if self._normalize else values)
        return vectors

    def embed_documents(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        if not texts:
            return []
        if any(not t or not t.strip() for t in texts):
            raise EmbeddingError("Cannot embed blank document text.")
        results: list[list[float]] = []
        step = max(1, min(batch_size, 50))
        for start in range(0, len(texts), step):
            results.extend(
                self._embed_batch(texts[start : start + step], task_type="RETRIEVAL_DOCUMENT")
            )
        return results

    def embed_query(self, query: str) -> list[float]:
        if not query or not query.strip():
            raise EmbeddingError("Query text cannot be empty.")
        return self._embed_batch([query.strip()], task_type="RETRIEVAL_QUERY")[0]

    def is_available(self) -> bool:
        return bool(self._api_key and self._model_name)
