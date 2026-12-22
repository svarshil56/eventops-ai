"""Service wiring for Phase 2 RAG ingestion, retrieval, and health checks."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from time import monotonic

from app.core.config import Settings
from app.core.state_store import PostgresStateStore
from app.rag.chunking.section_chunker import SectionAwareChunker
from app.rag.embeddings.base import Embedder
from app.rag.embeddings.gemini_embedder import GeminiEmbedder
from app.rag.embeddings.sentence_transformer_embedder import SentenceTransformerEmbedder
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.generation.base import LLMProvider, LLMProviderError
from app.rag.generation.gemini_provider import GeminiLLMProvider
from app.rag.generation.huggingface_provider import HuggingFaceInferenceProvider
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25_retriever import BM25Retriever
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.hybrid_retriever import HybridRetriever
from app.rag.vector_store.base import VectorStore, VectorStoreError
from app.rag.vector_store.chunk_store import LocalChunkStore
from app.rag.vector_store.pinecone_store import PineconeVectorStore
from app.rag.vector_store.postgres_chunk_store import PostgresChunkStore
from app.rag.vector_store.qdrant_store import QdrantVectorStore


def build_embedder(settings: Settings) -> Embedder:
    """Create the configured embedder (Gemini by default when GEMINI_API_KEY is set)."""
    gemini_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    if settings.embedding_provider == "gemini" and gemini_key:
        return GeminiEmbedder(
            api_key=gemini_key,
            model_name=settings.embedding_model_name,
            expected_dimension=settings.embedding_dimension,
            normalize_embeddings=settings.embedding_normalize,
            retry_attempts=settings.external_retry_attempts,
            retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
        )
    return SentenceTransformerEmbedder(
        model_name=settings.embedding_model_name,
        normalize_embeddings=settings.embedding_normalize,
    )


def build_pinecone_store(
    settings: Settings, expected_dimension: int | None = None
) -> PineconeVectorStore:
    """Create a PineconeVectorStore from Settings, raising VectorStoreError if unconfigured."""
    api_key = settings.pinecone_api_key.get_secret_value() if settings.pinecone_api_key else ""
    index_name = settings.pinecone_index_name or ""
    if not api_key or not index_name:
        raise VectorStoreError(
            "Pinecone is not configured. Set PINECONE_API_KEY and PINECONE_INDEX_NAME in .env."
        )
    return PineconeVectorStore(
        api_key=api_key,
        index_name=index_name,
        expected_dimension=expected_dimension,
        retry_attempts=settings.external_retry_attempts,
        retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
    )


def build_qdrant_store(
    settings: Settings, expected_dimension: int | None = None
) -> QdrantVectorStore:
    """Create a QdrantVectorStore from Settings, raising VectorStoreError if unconfigured."""
    url = (settings.qdrant_url or "").strip()
    collection_name = (settings.qdrant_collection_name or "").strip()
    if not url or not collection_name:
        raise VectorStoreError(
            "Qdrant is not configured. Set QDRANT_URL and QDRANT_COLLECTION_NAME in .env."
        )
    api_key = settings.qdrant_api_key.get_secret_value() if settings.qdrant_api_key else None
    return QdrantVectorStore(
        url=url,
        collection_name=collection_name,
        api_key=api_key,
        expected_dimension=expected_dimension,
        retry_attempts=settings.external_retry_attempts,
        retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
    )


def build_vector_store(settings: Settings, expected_dimension: int | None = None) -> VectorStore:
    """Create the active VectorStore adapter (Qdrant by default, Pinecone optional)."""
    if settings.vector_store_provider == "qdrant":
        return build_qdrant_store(settings, expected_dimension=expected_dimension)
    return build_pinecone_store(settings, expected_dimension=expected_dimension)


_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = _BACKEND_ROOT.parent if _BACKEND_ROOT.name == "backend" else _BACKEND_ROOT
_bm25_lock = Lock()
_bm25_cache: dict[tuple[str, int], tuple[float, BM25Retriever]] = {}


def _resolve_repo_path(raw: str) -> Path:
    """Resolve relative data paths against the repository root regardless of cwd."""
    p = Path(raw)
    return p if p.is_absolute() else (_REPO_ROOT / p).resolve()


def build_chunk_store(settings: Settings) -> LocalChunkStore:
    if settings.state_database_url:
        return PostgresChunkStore(settings)
    return LocalChunkStore(_resolve_repo_path(settings.rag_chunk_store_path))


def _build_bm25(settings: Settings, store: LocalChunkStore) -> BM25Retriever:
    if not settings.state_database_url:
        return BM25Retriever.from_chunk_store(store, default_top_k=settings.rag_top_k)
    key = (settings.active_vector_namespace, hash(settings.state_database_url.get_secret_value()))
    with _bm25_lock:
        cached = _bm25_cache.get(key)
        if cached and monotonic() - cached[0] < 15:
            return cached[1]
        index = BM25Retriever.from_chunk_store(store, default_top_k=settings.rag_top_k)
        if len(_bm25_cache) >= 8:
            _bm25_cache.clear()
        _bm25_cache[key] = (monotonic(), index)
        return index


def build_ingestion_pipeline(settings: Settings) -> IngestionPipeline:
    """Construct the live IngestionPipeline using configured services."""
    embedder = build_embedder(settings)
    vector_store = build_vector_store(settings)
    return IngestionPipeline(
        chunker=SectionAwareChunker(
            chunk_size_tokens=settings.rag_chunk_size_tokens,
            overlap_tokens=settings.rag_chunk_overlap_tokens,
        ),
        embedder=embedder,
        vector_store=vector_store,
        chunk_store=build_chunk_store(settings),
        namespace=settings.active_vector_namespace,
        manifest_path=_resolve_repo_path(settings.rag_ingest_manifest_path),
        manifest_store=(
            PostgresStateStore(settings, f"manifest:{settings.active_vector_namespace}")
            if settings.state_database_url
            else None
        ),
    )


def build_dense_retriever(settings: Settings) -> DenseRetriever:
    """Construct the live DenseRetriever using configured services."""
    return DenseRetriever(
        embedder=build_embedder(settings),
        vector_store=build_vector_store(settings),
        chunk_store=build_chunk_store(settings),
        namespace=settings.active_vector_namespace,
        default_top_k=settings.rag_top_k,
    )


def build_hybrid_retriever(settings: Settings) -> HybridRetriever:
    """Construct the HybridRetriever (Dense + BM25 -> RRF -> optional Cross-Encoder)."""
    chunk_store = build_chunk_store(settings)
    bm25 = _build_bm25(settings, chunk_store)
    dense = DenseRetriever(
        embedder=build_embedder(settings),
        vector_store=build_vector_store(settings),
        chunk_store=chunk_store,
        namespace=settings.active_vector_namespace,
        default_top_k=settings.rag_top_k,
    )
    reranker = (
        CrossEncoderReranker(
            model_name=settings.rag_reranker_model_name,
            enabled=settings.rag_reranker_enabled,
        )
        if settings.rag_reranker_enabled
        else None
    )
    return HybridRetriever(
        dense_retriever=dense,
        bm25_retriever=bm25,
        reranker=reranker,
        rrf_k=settings.rag_rrf_k,
        candidate_pool_size=settings.rag_candidate_pool_size,
        default_top_k=settings.rag_top_k,
    )


def build_answer_generator(settings: Settings) -> GroundedAnswerGenerator:
    """Construct GroundedAnswerGenerator using Gemini (preferred) or Hugging Face."""
    gemini_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    provider: LLMProvider
    if gemini_key:
        model_name = (
            settings.llm_model_name
            if settings.llm_model_name and "mistral" not in settings.llm_model_name.lower()
            else "gemini-3.5-flash-lite"
        )
        provider = GeminiLLMProvider(
            api_key=gemini_key,
            model_name=model_name,
            timeout_seconds=settings.llm_timeout_seconds,
            retry_attempts=settings.external_retry_attempts,
            retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
        )
    else:
        token = settings.hf_token.get_secret_value() if settings.hf_token else ""
        if not token:
            raise LLMProviderError("GEMINI_API_KEY or HF_TOKEN is required for answer generation.")
        provider = HuggingFaceInferenceProvider(
            api_token=token,
            model_name=settings.llm_model_name,
            timeout_seconds=settings.llm_timeout_seconds,
            retry_attempts=settings.external_retry_attempts,
            retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
        )
    return GroundedAnswerGenerator(
        provider=provider,
        temperature=settings.llm_temperature,
        max_output_tokens=settings.llm_max_output_tokens,
        min_evidence_chunks=settings.rag_min_evidence_chunks,
        min_relevance_score=settings.rag_min_relevance_score,
    )
