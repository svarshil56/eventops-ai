"""Environment-based application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or .env file.

    External service credentials (Neon, Pinecone, Hugging Face) are optional in
    Phase 0 so the application foundation can start and be tested independently.
    They will be enforced strictly as each corresponding phase is enabled.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_env: Literal["development", "staging", "production", "test", "demo"] = "development"
    demo_mode: bool = False
    app_name: str = "EventOps AI"
    app_version: str = "0.1.0"
    app_debug: bool = False
    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: str = "http://localhost:3000"

    # Neon PostgreSQL (Phase 1+)
    database_url: SecretStr | None = None
    db_statement_timeout_ms: int = Field(default=5000, ge=500, le=30000)
    db_max_rows: int = Field(default=100, ge=1, le=500)

    # Pinecone (Phase 2+)
    pinecone_api_key: SecretStr | None = None
    pinecone_index_name: str | None = None
    pinecone_namespace: str = "eventops-dev"

    # Embedding Model (Phase 2+)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_normalize: bool = True

    # LLM (Phase 4+)
    hf_token: SecretStr | None = None
    llm_model_name: str = "mistralai/Mistral-7B-Instruct-v0.3"
    llm_temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    llm_max_output_tokens: int = Field(default=512, ge=32, le=4096)
    llm_timeout_seconds: float = Field(default=30.0, gt=0.0, le=120.0)
    rag_min_evidence_chunks: int = Field(default=1, ge=1, le=20)
    rag_min_relevance_score: float = Field(default=0.0, ge=-10.0, le=10.0)

    # RAG Configuration
    rag_top_k: int = Field(default=5, ge=1, le=50)
    rag_rerank_top_k: int = Field(default=5, ge=1, le=50)
    rag_rrf_k: int = Field(default=60, ge=1, le=1000)
    rag_candidate_pool_size: int = Field(default=20, ge=1, le=200)
    rag_reranker_enabled: bool = False
    rag_reranker_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    rag_chunk_size_tokens: int = Field(default=500, ge=50, le=2000)
    rag_chunk_overlap_tokens: int = Field(default=75, ge=0, le=500)
    rag_chunk_store_path: str = "data/processed/chunks_store.json"
    rag_ingest_manifest_path: str = "data/processed/ingestion_manifest.json"
    rag_allowed_ingest_root: str = "data/documents"
    rag_max_file_size_mb: int = Field(default=25, ge=1, le=200)
    rag_admin_api_key: SecretStr | None = None

    # External Service Reliability
    external_retry_attempts: int = Field(default=3, ge=1, le=5)
    external_retry_base_delay_seconds: float = Field(default=0.5, ge=0.0, le=10.0)

    # Alert Configuration
    registration_warning_threshold: float = Field(default=85.0, gt=0.0, le=100.0)
    alert_monitor_interval_minutes: int = Field(default=15, ge=1, le=1440)
    alert_hysteresis_pct: float = Field(default=2.0, ge=0.0, le=20.0)
    alert_admin_api_key: SecretStr | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive config summary safe for logging."""
        return {
            "app_name": self.app_name,
            "app_env": self.app_env,
            "app_version": self.app_version,
            "app_debug": self.app_debug,
            "database_configured": self.database_url is not None
            and bool(self.database_url.get_secret_value()),
            "pinecone_configured": self.pinecone_api_key is not None
            and bool(self.pinecone_api_key.get_secret_value()),
            "llm_configured": self.hf_token is not None and bool(self.hf_token.get_secret_value()),
            "registration_warning_threshold": self.registration_warning_threshold,
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings singleton instance."""
    return Settings()
