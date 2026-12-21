"""API route for unified SQL + RAG event intelligence queries."""

from fastapi import APIRouter, Depends

from app.api.dependencies import SettingsDep
from app.core.auth import CurrentUserDep, require_operator
from app.intelligence.service import handle_intelligence_query
from app.schemas.intelligence import IntelligenceQueryRequest, IntelligenceQueryResponse
from app.schemas.rag import CitationSchema

router = APIRouter(
    prefix="/api/intelligence", tags=["intelligence"], dependencies=[Depends(require_operator)]
)


@router.post("/query", response_model=IntelligenceQueryResponse, summary="Unified SQL + RAG query")
def intelligence_query(
    payload: IntelligenceQueryRequest,
    settings: SettingsDep,
    _user: CurrentUserDep,
) -> IntelligenceQueryResponse:
    """Route a question to read-only SQL tools, RAG, or both while distinguishing sources."""
    result = handle_intelligence_query(
        payload.question,
        settings,
        top_k=payload.top_k,
        document_type=payload.document_type,
    )
    return IntelligenceQueryResponse(
        answer=result.answer,
        source_type=result.source_type,
        status=result.status,
        data_retrieved_at=result.data_retrieved_at,
        metrics=result.metrics,
        citations=[
            CitationSchema(
                document_id=c.document_id,
                document_name=c.document_name,
                chunk_id=c.chunk_id,
                page_number=c.page_number,
                page_end=c.page_end,
                event_id=c.event_id,
                source_reference=c.source_reference,
            )
            for c in result.citations
        ],
        warnings=result.warnings,
    )
