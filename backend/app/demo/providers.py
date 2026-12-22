"""Deterministic demo implementations compatible with production service Protocols.

These providers NEVER contact Neon PostgreSQL, Pinecone, or Hugging Face.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from app.database.connection import DatabaseError, assert_readonly_sql
from app.rag.generation.base import LLMRequest, LLMResponse

_WORD_RE = re.compile(r"[a-z0-9]+")
_EVIDENCE_SPLIT_RE = re.compile(r"\[Evidence \d+\]\s*")
_STOPWORDS = {
    "what",
    "are",
    "the",
    "for",
    "and",
    "how",
    "many",
    "have",
    "has",
    "its",
    "does",
    "can",
    "you",
    "tell",
    "about",
    "with",
    "that",
    "this",
    "from",
    "there",
    "is",
    "of",
    "in",
    "to",
    "a",
    "an",
    "on",
    "at",
    "or",
    "by",
    "as",
    "be",
}


def _tokens(text: str) -> list[str]:
    return [tok for tok in _WORD_RE.findall(text.lower()) if tok not in _STOPWORDS]


class DeterministicDemoEmbedder:
    """Fast local hashing embedder implementing the Embedder protocol (32D normalized)."""

    model_name = "demo-local-hash-32d"
    dimension = 32

    def _encode_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        for tok in _tokens(text):
            idx = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16) % self.dimension
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return [1.0 / math.sqrt(self.dimension)] * self.dimension
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        return self._encode_one(query)

    def is_available(self) -> bool:
        return True


class DeterministicDemoLLMProvider:
    """Deterministic extractive responder clearly tagged as a non-LLM demo provider."""

    model_name = "demo-deterministic-extractive"

    def generate(self, request: LLMRequest) -> LLMResponse:
        question_part, _, rest = request.user_prompt.partition("Supplied Evidence:")
        q_terms = set(_tokens(question_part.replace("Question:", "")))

        blocks = _EVIDENCE_SPLIT_RE.split(rest)
        best_chunk_id: str | None = None
        best_text = ""
        best_overlap = 0
        wants_rules = bool(q_terms.intersection({"rule", "rules", "eligibility", "format"}))

        for block in blocks:
            if "chunk_id:" not in block or "text:" not in block:
                continue
            cid_match = re.search(r"chunk_id:\s*(\S+)", block)
            text_match = re.search(r"text:\s*(.+)", block, re.DOTALL)
            if not cid_match or not text_match:
                continue
            chunk_text = text_match.group(1).split("Return only the JSON")[0].strip()
            section = re.search(r"section:\s*([^\n]+)", block)
            section_terms = set(_tokens(section.group(1))) if section else set()
            overlap = len(q_terms & set(_tokens(chunk_text))) + 5 * len(q_terms & section_terms)
            if wants_rules:
                rule_lines = [
                    line.strip() for line in chunk_text.splitlines() if "rules" in line.lower()
                ]
                if rule_lines:
                    overlap += 2
                    chunk_text = "\n".join(rule_lines)
            if overlap > best_overlap:
                best_overlap = overlap
                best_chunk_id = cid_match.group(1).strip()
                best_text = chunk_text

        if not best_chunk_id or best_overlap < 2:
            payload = {
                "answer": (
                    "[DEMO PROVIDER] The supplied demo documents do not contain enough evidence "
                    "to answer this question."
                ),
                "abstained": True,
                "conflict_detected": False,
                "cited_chunk_ids": [],
            }
        else:
            snippet = best_text[:320].strip()
            if len(best_text) > 320:
                snippet += "…"
            payload = {
                "answer": f"[DEMO PROVIDER] Based on demo documentation: {snippet}",
                "abstained": False,
                "conflict_detected": False,
                "cited_chunk_ids": [best_chunk_id],
            }

        return LLMResponse(
            text=json.dumps(payload),
            model_name=self.model_name,
            latency_ms=1.0,
        )


class DemoReadOnlyExecutor:
    """In-memory aggregate SQL executor backed exclusively by data/demo/events.json."""

    def __init__(self, events_path: Path) -> None:
        raw = json.loads(events_path.read_text(encoding="utf-8"))
        self._events: list[dict[str, Any]] = list(raw["events"])

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | None = None,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        assert_readonly_sql(sql)
        event_filter = (params or {}).get("event_name")
        rows = list(self._events)
        if event_filter:
            lowered = str(event_filter).lower()
            rows = [r for r in rows if str(r.get("event_name", "")).lower() == lowered]

        sql_upper = sql.upper()
        if "AS PARTICIPANT_COUNT" in sql_upper:
            raise DatabaseError("Unique participant counts are unavailable in the sample data.")
        if "UTILISATION_PCT" in sql_upper:
            result = []
            for r in rows:
                reg = r.get("registration_count")
                cap = r.get("capacity")
                util = (
                    round((reg / cap) * 100, 2) if (reg is not None and cap and cap > 0) else None
                )
                result.append(
                    {
                        "event_id": r["event_id"],
                        "event_name": r["event_name"],
                        "registration_count": reg,
                        "capacity": cap,
                        "utilisation_pct": util,
                    }
                )
            result.sort(
                key=lambda x: (
                    x["utilisation_pct"] is None,
                    -(x["utilisation_pct"] or 0),
                    x["event_name"],
                )
            )
            return result[:limit]

        if "START_TIME" in sql_upper:
            return [
                {
                    "event_id": r["event_id"],
                    "event_name": r["event_name"],
                    "event_date": r["event_date"],
                    "start_time": r["start_time"],
                    "end_time": r["end_time"],
                    "venue": r["venue"],
                }
                for r in rows
            ][:limit]

        if "REGISTRATION_COUNT" in sql_upper:
            rows.sort(
                key=lambda x: (
                    -(x.get("registration_count") or 0),
                    x["event_name"],
                )
            )
            out = [
                {
                    "event_id": r["event_id"],
                    "event_name": r["event_name"],
                    "registration_count": r.get("registration_count") or 0,
                }
                for r in rows
            ]
            if "LIMIT 1" in sql_upper:
                return out[:1]
            return out[:limit]

        return [
            {
                "event_id": r["event_id"],
                "event_name": r["event_name"],
                "event_date": r["event_date"],
                "venue": r["venue"],
                "capacity": r.get("capacity"),
            }
            for r in rows
        ][:limit]
