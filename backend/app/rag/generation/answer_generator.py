"""End-to-end grounded answer generation with citation validation and abstention."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from app.rag.generation.abstention import (
    AnswerStatus,
    classify_answer_status,
    has_sufficient_evidence,
)
from app.rag.generation.base import LLMProvider, LLMProviderError, LLMRequest
from app.rag.generation.citations import Citation, validate_citations
from app.rag.generation.prompts import (
    GROUNDED_SYSTEM_PROMPT,
    PROMPT_VERSION,
    build_user_prompt,
)
from app.rag.models import RetrievalResult

logger = logging.getLogger(__name__)

_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


@dataclass(frozen=True)
class GroundedAnswer:
    """Final validated response from the grounded RAG generation pipeline."""

    status: AnswerStatus
    answer: str
    abstained: bool
    conflict_detected: bool
    citations: list[Citation] = field(default_factory=list)
    invalid_citations_removed: int = 0
    prompt_version: str = PROMPT_VERSION
    model_name: str | None = None
    generation_latency_ms: float | None = None
    error_detail: str | None = None


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    """Parse structured JSON returned by the LLM (tolerates fenced code blocks)."""
    text = raw_text.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK_RE.search(text)
        if not match:
            raise LLMProviderError("LLM output was not valid JSON.") from None
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise LLMProviderError("LLM output contained malformed JSON.") from exc

    if not isinstance(parsed, dict) or "answer" not in parsed:
        raise LLMProviderError("LLM JSON response missing required 'answer' field.")
    return parsed


class GroundedAnswerGenerator:
    """Generates strictly cited, evidence-grounded answers from retrieved chunks."""

    def __init__(
        self,
        *,
        provider: LLMProvider,
        temperature: float = 0.1,
        max_output_tokens: int = 512,
        min_evidence_chunks: int = 1,
        min_relevance_score: float = 0.0,
    ) -> None:
        self._provider = provider
        self._temperature = temperature
        self._max_output_tokens = max_output_tokens
        self._min_evidence_chunks = min_evidence_chunks
        self._min_relevance_score = min_relevance_score

    def generate_answer(
        self,
        question: str,
        retrieved_chunks: list[RetrievalResult],
    ) -> GroundedAnswer:
        """Apply evidence checks, call the LLM, validate citations, and classify outcome."""
        if not has_sufficient_evidence(
            retrieved_chunks,
            min_chunks=self._min_evidence_chunks,
            min_score=self._min_relevance_score,
        ):
            return GroundedAnswer(
                status=AnswerStatus.INSUFFICIENT_EVIDENCE,
                answer=(
                    "I cannot answer this question because there is insufficient evidence "
                    "in the indexed event documents."
                ),
                abstained=True,
                conflict_detected=False,
                citations=[],
            )

        request = LLMRequest(
            system_prompt=GROUNDED_SYSTEM_PROMPT,
            user_prompt=build_user_prompt(question, retrieved_chunks),
            temperature=self._temperature,
            max_output_tokens=self._max_output_tokens,
        )

        try:
            llm_response = self._provider.generate(request)
            parsed = parse_llm_json(llm_response.text)
        except LLMProviderError as exc:
            logger.error("Grounded answer generation failed: %s", exc)
            return GroundedAnswer(
                status=AnswerStatus.GENERATION_FAILED,
                answer="Unable to generate an answer at this time.",
                abstained=True,
                conflict_detected=False,
                citations=[],
                model_name=self._provider.model_name,
                error_detail=str(exc),
            )

        raw_answer = str(parsed.get("answer", "")).strip()
        model_abstained = bool(parsed.get("abstained", False))
        conflict_detected = bool(parsed.get("conflict_detected", False))
        raw_cited_ids = parsed.get("cited_chunk_ids") or []
        if not isinstance(raw_cited_ids, list):
            raw_cited_ids = []

        citation_check = validate_citations(raw_cited_ids, retrieved_chunks)
        if citation_check.invalid_chunk_ids:
            logger.warning(
                "Removed %d invalid citation ID(s) from model output.",
                len(citation_check.invalid_chunk_ids),
            )

        status = classify_answer_status(
            model_abstained=model_abstained,
            conflict_detected=conflict_detected,
            valid_citation_count=len(citation_check.valid_citations),
        )

        if status == AnswerStatus.INSUFFICIENT_EVIDENCE and not model_abstained:
            # Model failed to provide any valid retrieved citation; abstain safely.
            return GroundedAnswer(
                status=AnswerStatus.INSUFFICIENT_EVIDENCE,
                answer=(
                    "I cannot verify an answer with valid citations from the available "
                    "event documents. Please confirm with the event organiser."
                ),
                abstained=True,
                conflict_detected=conflict_detected,
                citations=[],
                invalid_citations_removed=len(citation_check.invalid_chunk_ids),
                model_name=llm_response.model_name,
                generation_latency_ms=llm_response.latency_ms,
            )

        return GroundedAnswer(
            status=status,
            answer=raw_answer or "Insufficient evidence in the supplied documents.",
            abstained=status == AnswerStatus.INSUFFICIENT_EVIDENCE,
            conflict_detected=conflict_detected,
            citations=citation_check.valid_citations,
            invalid_citations_removed=len(citation_check.invalid_chunk_ids),
            model_name=llm_response.model_name,
            generation_latency_ms=llm_response.latency_ms,
        )
