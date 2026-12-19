"""Service wiring for Phase 2 RAG ingestion, retrieval, and health checks."""

from __future__ import annotations

from pathlib import Path

from app.core.config import Settings
from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.embeddings.sentence_transformer_embedder import SentenceTransformerEmbedder
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.generation.base import LLMProviderError
from app.rag.generation.huggingface_provider import HuggingFaceInferenceProvider
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25_retriever import BM25Retriever
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.hybrid_retriever import HybridRetriever
from app.rag.vector_store.base import VectorStoreError
from app.rag.vector_store.chunk_store import LocalChunkStore
from app.rag.vector_store.pinecone_store import PineconeVectorStore


def build_embedder(settings: Settings) -> SentenceTransformerEmbedder:
    """Create the configured SentenceTransformerEmbedder instance."""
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


def build_ingestion_pipeline(settings: Settings) -> IngestionPipeline:
    """Construct the live IngestionPipeline using configured services."""
    embedder = build_embedder(settings)
    vector_store = build_pinecone_store(settings)
    return IngestionPipeline(
        chunker=FixedSizeChunker(
            chunk_size_tokens=settings.rag_chunk_size_tokens,
            overlap_tokens=settings.rag_chunk_overlap_tokens,
        ),
        embedder=embedder,
        vector_store=vector_store,
        chunk_store=LocalChunkStore(Path(settings.rag_chunk_store_path)),
        namespace=settings.pinecone_namespace,
        manifest_path=Path(settings.rag_ingest_manifest_path),
    )


def build_dense_retriever(settings: Settings) -> DenseRetriever:
    """Construct the live DenseRetriever using configured services."""
    return DenseRetriever(
        embedder=build_embedder(settings),
        vector_store=build_pinecone_store(settings),
        chunk_store=LocalChunkStore(Path(settings.rag_chunk_store_path)),
        namespace=settings.pinecone_namespace,
        default_top_k=settings.rag_top_k,
    )


def build_hybrid_retriever(settings: Settings) -> HybridRetriever:
    """Construct the HybridRetriever (Dense + BM25 -> RRF -> optional Cross-Encoder)."""
    chunk_store = LocalChunkStore(Path(settings.rag_chunk_store_path))
    bm25 = BM25Retriever.from_chunk_store(chunk_store, default_top_k=settings.rag_top_k)
    dense = DenseRetriever(
        embedder=build_embedder(settings),
        vector_store=build_pinecone_store(settings),
        chunk_store=chunk_store,
        namespace=settings.pinecone_namespace,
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
    """Construct GroundedAnswerGenerator backed by Hugging Face Inference API."""
    token = settings.hf_token.get_secret_value() if settings.hf_token else ""
    if not token:
        raise LLMProviderError("HF_TOKEN is not configured for answer generation.")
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
