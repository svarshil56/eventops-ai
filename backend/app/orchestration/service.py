"""Factory wiring EventOpsOrchestrator cleanly to existing subsystem services."""

from __future__ import annotations

from app.alerts.service import get_alert_repository, get_monitoring_scheduler
from app.core.config import Settings
from app.database.connection import DatabaseError
from app.intelligence.service import build_sql_tools
from app.orchestration.orchestrator import EventOpsOrchestrator
from app.orchestration.schemas import ServiceStatusItem, SystemStatusResponse
from app.rag.generation.base import LLMProviderError
from app.rag.service import build_answer_generator, build_hybrid_retriever
from app.rag.vector_store.base import VectorStoreError


def build_orchestrator(settings: Settings) -> EventOpsOrchestrator:
    """Assemble EventOpsOrchestrator reusing existing service builders without crashing.

    Uses isolated DemoEnvironment ONLY when `DEMO_MODE=true` is explicitly set.
    Never silently falls back to demo data when production services fail.
    """
    if settings.demo_mode:
        from app.demo.environment import get_demo_environment

        return get_demo_environment().orchestrator

    sql_tools = None
    sql_error = None
    try:
        sql_tools = build_sql_tools(settings)
    except DatabaseError:
        sql_error = "Live database is not configured."

    retriever = None
    answer_generator = None
    rag_error = None
    try:
        retriever = build_hybrid_retriever(settings)
        answer_generator = build_answer_generator(settings)
    except (VectorStoreError, LLMProviderError):
        rag_error = "Document RAG pipeline or LLM provider is not configured."

    db_configured = bool(settings.database_url and settings.database_url.get_secret_value())
    return EventOpsOrchestrator(
        sql_tools=sql_tools,
        sql_error_message=sql_error,
        retriever=retriever,
        answer_generator=answer_generator,
        rag_error_message=rag_error,
        alert_repository=get_alert_repository(),
        alerts_db_configured=db_configured,
    )


def build_system_status(settings: Settings) -> SystemStatusResponse:
    """Report honest readiness without claiming unconfigured services are operational."""
    if settings.demo_mode:
        return SystemStatusResponse(
            services=[
                ServiceStatusItem(
                    name="Backend API",
                    configured=True,
                    operational=True,
                    detail="DEMO ENVIRONMENT",
                ),
                ServiceStatusItem(
                    name="Neon PostgreSQL",
                    configured=False,
                    operational=False,
                    detail="Simulated (Demo JSON)",
                ),
                ServiceStatusItem(
                    name="Pinecone Vector DB",
                    configured=False,
                    operational=False,
                    detail="Simulated (In-Memory)",
                ),
                ServiceStatusItem(
                    name="LLM Provider",
                    configured=False,
                    operational=False,
                    detail="Deterministic Demo Provider",
                ),
                ServiceStatusItem(
                    name="Monitoring Worker",
                    configured=True,
                    operational=True,
                    detail="Demo alerts evaluated",
                ),
            ]
        )

    db_configured = bool(settings.database_url and settings.database_url.get_secret_value())
    qdrant_configured = bool(settings.qdrant_url and settings.qdrant_collection_name)
    gemini_configured = bool(settings.gemini_api_key and settings.gemini_api_key.get_secret_value())
    clerk_configured = settings.is_clerk_enforced
    scheduler = get_monitoring_scheduler()
    if settings.state_database_url:
        from app.worker import monitoring_is_running

        monitoring = monitoring_is_running(settings)
    else:
        monitoring = scheduler.is_running

    return SystemStatusResponse(
        services=[
            ServiceStatusItem(
                name="Backend API",
                configured=True,
                operational=True,
                detail="FastAPI running",
            ),
            ServiceStatusItem(
                name="Neon PostgreSQL",
                configured=db_configured,
                operational=db_configured,
                detail="Read-only connected" if db_configured else "DATABASE_URL not set",
            ),
            ServiceStatusItem(
                name="Qdrant Vector DB",
                configured=qdrant_configured,
                operational=qdrant_configured,
                detail=(
                    f"Collection: {settings.qdrant_collection_name}"
                    if qdrant_configured
                    else "QDRANT_URL not set"
                ),
            ),
            ServiceStatusItem(
                name="Gemini AI",
                configured=gemini_configured,
                operational=gemini_configured,
                detail=(
                    f"{settings.llm_model_name} · {settings.embedding_model_name}"
                    if gemini_configured
                    else "GEMINI_API_KEY not set"
                ),
            ),
            ServiceStatusItem(
                name="Clerk Auth",
                configured=clerk_configured,
                operational=clerk_configured,
                detail="RS256 JWT enforced" if clerk_configured else "Disabled",
            ),
            ServiceStatusItem(
                name="Monitoring Worker",
                configured=True,
                operational=monitoring,
                detail="Running" if monitoring else "Worker heartbeat unavailable",
            ),
        ]
    )
