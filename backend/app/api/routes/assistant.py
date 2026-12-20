"""Unified EventOps AI assistant and system status routes."""

from fastapi import APIRouter

from app.api.dependencies import SettingsDep
from app.core.auth import CurrentUserDep
from app.orchestration.schemas import (
    AssistantQueryRequest,
    AssistantQueryResponse,
    SystemStatusResponse,
)
from app.orchestration.service import build_orchestrator, build_system_status

router = APIRouter(prefix="/api", tags=["assistant"])


@router.post(
    "/assistant/query",
    response_model=AssistantQueryResponse,
    summary="Unified orchestrated query across RAG, SQL, and Alerts",
)
def assistant_query(
    payload: AssistantQueryRequest,
    settings: SettingsDep,
    _user: CurrentUserDep,
) -> AssistantQueryResponse:
    orchestrator = build_orchestrator(settings)
    result = orchestrator.handle_query(
        payload.question,
        context_messages=payload.context_messages,
        top_k=payload.top_k if payload.top_k is not None else settings.rag_top_k,
        document_type=payload.document_type,
    )
    return AssistantQueryResponse(
        request_id=result.request_id,
        intent=result.intent,
        answer=result.answer,
        status=result.status,
        sources=result.sources,
        execution=result.execution,
        latencies_ms=result.latencies_ms,
        warnings=result.warnings,
    )


@router.get(
    "/system/status",
    response_model=SystemStatusResponse,
    summary="Honest subsystem configuration and operational status",
)
def system_status(settings: SettingsDep) -> SystemStatusResponse:
    return build_system_status(settings)
