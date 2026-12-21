from app.api.routes.assistant import _public_response
from app.orchestration.response_composer import OrchestratedResponse


def test_public_response_omits_internal_diagnostics() -> None:
    result = OrchestratedResponse(
        request_id="test",
        intent="COMBINED_QUERY",
        answer="The event starts at noon.",
        status="partial",
        sources={
            "database": {"status": "success", "metrics": [{"internal": 1}], "error": "private"},
            "documents": {
                "status": "success",
                "citations": [
                    {
                        "document_name": "Event rules",
                        "page_number": 2,
                        "excerpt": "Bring your pass.",
                        "source_reference": "private/path",
                        "chunk_id": "internal-id",
                    }
                ],
            },
        },
        execution={"database_executed": True},
        latencies_ms={"internal": 15},
        warnings=["Private provider details"],
    )
    response = _public_response(result)
    assert response.sources["database"] == {"status": "success"}
    assert response.sources["documents"]["citations"][0]["chunk_id"] == "source-1"
    assert "source_reference" not in response.sources["documents"]["citations"][0]
    assert response.execution == {}
    assert response.latencies_ms == {}
    assert response.warnings == ["Some festival information may be incomplete."]
