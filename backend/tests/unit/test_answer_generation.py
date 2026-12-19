"""Unit tests for Phase 4 grounded answer generation, citations, abstention, and /api/rag/ask."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.rag.evaluation.generation_metrics import (
    abstention_accuracy,
    citation_accuracy,
    citation_completeness,
    unsupported_claim_rate,
)
from app.rag.generation.abstention import AnswerStatus
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.generation.base import LLMProviderError, LLMRequest, LLMResponse
from app.rag.generation.citations import validate_citations
from app.rag.generation.huggingface_provider import HuggingFaceInferenceProvider
from app.rag.generation.prompts import build_user_prompt
from app.rag.models import RetrievalResult


def _chunk(chunk_id: str, text: str, score: float = 0.8, page: int = 2) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id="doc-1",
        document_name="event_rules.pdf",
        document_type="rulebook",
        page_number=page,
        page_end=page,
        chunk_index=0,
        score=score,
        text=text,
        source_reference="rulebooks/event_rules.pdf",
        event_id="evt-a",
    )


class _StubProvider:
    model_name = "stub-llm"

    def __init__(self, output: str | Exception) -> None:
        self._output = output

    def generate(self, _request: LLMRequest) -> LLMResponse:
        if isinstance(self._output, Exception):
            raise self._output
        return LLMResponse(text=self._output, model_name=self.model_name, latency_ms=12.5)


def test_prompt_construction_includes_metadata_and_question() -> None:
    prompt = build_user_prompt("What is team size?", [_chunk("c1", "Max 4 members.", page=4)])
    assert "What is team size?" in prompt
    assert "chunk_id: c1" in prompt
    assert "page: 4" in prompt
    assert "Max 4 members." in prompt


def test_citation_validation_strips_invented_ids_and_deduplicates() -> None:
    retrieved = [_chunk("c1", "Max 4.", page=3)]
    res = validate_citations(["c1", "fake-id", "c1"], retrieved)
    assert len(res.valid_citations) == 1
    assert res.valid_citations[0].chunk_id == "c1"
    assert res.valid_citations[0].page_number == 3
    assert res.invalid_chunk_ids == ["fake-id"]


def test_generator_successful_grounded_answer() -> None:
    payload = json.dumps(
        {
            "answer": "Maximum team size is 4 participants.",
            "abstained": False,
            "conflict_detected": False,
            "cited_chunk_ids": ["c1", "hallucinated-99"],
        }
    )
    gen = GroundedAnswerGenerator(provider=_StubProvider(payload))
    out = gen.generate_answer("Max team size?", [_chunk("c1", "Max team size is 4.")])
    assert out.status == AnswerStatus.ANSWERED
    assert out.abstained is False
    assert len(out.citations) == 1
    assert out.citations[0].chunk_id == "c1"
    assert out.invalid_citations_removed == 1


def test_generator_abstains_on_empty_context() -> None:
    gen = GroundedAnswerGenerator(provider=_StubProvider("{}"))
    out = gen.generate_answer("Max team size?", [])
    assert out.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert out.abstained is True
    assert out.citations == []


def test_generator_abstains_when_model_emits_no_valid_citations() -> None:
    payload = json.dumps(
        {
            "answer": "Teams can have 10 members.",
            "abstained": False,
            "conflict_detected": False,
            "cited_chunk_ids": ["invented-1"],
        }
    )
    gen = GroundedAnswerGenerator(provider=_StubProvider(payload))
    out = gen.generate_answer("Team size?", [_chunk("c1", "Max 4.")])
    assert out.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert out.abstained is True
    assert out.invalid_citations_removed == 1


def test_generator_reports_conflicting_evidence() -> None:
    payload = json.dumps(
        {
            "answer": "Sources disagree: Document A says 4 members, Document B says 5 members.",
            "abstained": False,
            "conflict_detected": True,
            "cited_chunk_ids": ["c1", "c2"],
        }
    )
    gen = GroundedAnswerGenerator(provider=_StubProvider(payload))
    out = gen.generate_answer(
        "Team size?", [_chunk("c1", "Max 4."), _chunk("c2", "Max 5.")]
    )
    assert out.status == AnswerStatus.CONFLICTING_EVIDENCE
    assert out.conflict_detected is True
    assert len(out.citations) == 2


def test_generator_handles_invalid_json_and_provider_error() -> None:
    bad_json = GroundedAnswerGenerator(provider=_StubProvider("not json at all"))
    assert bad_json.generate_answer("q", [_chunk("c1", "x")]).status == (
        AnswerStatus.GENERATION_FAILED
    )

    failing = GroundedAnswerGenerator(provider=_StubProvider(LLMProviderError("timeout")))
    res = failing.generate_answer("q", [_chunk("c1", "x")])
    assert res.status == AnswerStatus.GENERATION_FAILED
    assert res.abstained is True


def test_hf_provider_parses_response_and_handles_timeout() -> None:
    def _ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-token"
        return httpx.Response(
            200, json={"choices": [{"message": {"content": '{"answer":"ok"}'}}]}
        )

    client = httpx.Client(transport=httpx.MockTransport(_ok_handler))
    provider = HuggingFaceInferenceProvider(
        api_token="test-token",
        model_name="mock/model",
        http_client=client,
        retry_attempts=1,
    )
    resp = provider.generate(LLMRequest(system_prompt="sys", user_prompt="usr"))
    assert resp.text == '{"answer":"ok"}'

    def _timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    timeout_client = httpx.Client(transport=httpx.MockTransport(_timeout_handler))
    timeout_provider = HuggingFaceInferenceProvider(
        api_token="test-token",
        model_name="mock/model",
        http_client=timeout_client,
        retry_attempts=1,
    )
    with pytest.raises(LLMProviderError, match="timed out"):
        timeout_provider.generate(LLMRequest(system_prompt="sys", user_prompt="usr"))


def test_generation_evaluation_metrics() -> None:
    assert citation_accuracy(["c1", "c2"], {"c1", "c9"}) == pytest.approx(0.5)
    assert citation_completeness(["c1", "c2"], {"c1", "c9"}) == pytest.approx(0.5)
    assert abstention_accuracy([(True, True), (False, False), (True, False)]) == pytest.approx(
        2 / 3
    )
    assert unsupported_claim_rate([1, 0], [3, 2]) == pytest.approx(0.2)


def test_rag_ask_endpoint_returns_503_when_unconfigured() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
        hf_token=None,
    )
    client = TestClient(app)

    response = client.post("/api/rag/ask", json={"question": "What is the team size?"})
    assert response.status_code == 503
