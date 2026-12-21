"""Unified SAARTHI assistant and system status routes."""

from fastapi import APIRouter

from app.api.dependencies import SettingsDep
from app.core.auth import CurrentUserDep, OperatorDep
from app.orchestration.response_composer import OrchestratedResponse
from app.orchestration.schemas import (
    AssistantQueryRequest,
    AssistantQueryResponse,
    SystemStatusResponse,
)
from app.orchestration.service import build_orchestrator, build_system_status

router = APIRouter(prefix="/api", tags=["assistant"])


def _public_response(result: OrchestratedResponse) -> AssistantQueryResponse:
    """Return only the information needed by the participant chat."""
    sources = {}
    if "festival" in result.sources:
        sources["festival"] = result.sources["festival"]
    festival = result.sources.get("database")
    if festival:
        sources["database"] = {
            key: festival[key] for key in ("status", "retrieved_at") if key in festival
        }
    documents = result.sources.get("documents")
    if documents:
        sources["documents"] = {
            key: documents[key]
            for key in ("status", "abstained", "conflict_detected")
            if key in documents
        }
        sources["documents"]["citations"] = [
            {
                **{
                    key: citation[key]
                    for key in ("document_name", "page_number", "page_end", "excerpt")
                    if key in citation
                },
                "chunk_id": f"source-{index}",
            }
            for index, citation in enumerate(documents.get("citations", []), start=1)
        ]
    return AssistantQueryResponse(
        request_id=result.request_id,
        intent=result.intent,
        answer=result.answer,
        status=result.status,
        sources=sources,
        warnings=["Some festival information may be incomplete."] if result.warnings else [],
    )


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
    if settings.app_env in {"production", "staging"}:
        return _public_response(result)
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
def system_status(settings: SettingsDep, _user: OperatorDep) -> SystemStatusResponse:
    return build_system_status(settings)
