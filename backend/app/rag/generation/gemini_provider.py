"""Google Gemini REST LLM provider implementing the SAARTHI LLMProvider protocol."""

from __future__ import annotations

import logging
import time

import httpx

from app.core.retry import retry_with_backoff
from app.rag.generation.base import LLMProviderError, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiLLMProvider:
    """Calls Gemini `generateContent` REST endpoint with zero extra SDK dependencies."""

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-3.5-flash-lite",
        timeout_seconds: float = 30.0,
        retry_attempts: int = 3,
        retry_base_delay_seconds: float = 0.5,
    ) -> None:
        if not api_key or not api_key.strip():
            raise LLMProviderError("GEMINI_API_KEY is required for GeminiLLMProvider.")
        self._api_key = api_key.strip()
        self._model_name = model_name.strip() or "gemini-3.5-flash-lite"
        self._timeout = timeout_seconds
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds

    @property
    def model_name(self) -> str:
        return self._model_name

    def generate(self, request: LLMRequest) -> LLMResponse:
        url = f"{_BASE_URL}/models/{self._model_name}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": request.system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": request.user_prompt}]}],
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": max(request.max_output_tokens, 1024),
                "responseMimeType": "application/json",
            },
        }
        started = time.perf_counter()

        def _call() -> dict:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(url, headers={"x-goog-api-key": self._api_key}, json=payload)
                resp.raise_for_status()
                return resp.json()

        try:
            data = retry_with_backoff(
                _call,
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="gemini_generate_content",
            )
        except Exception as exc:
            raise LLMProviderError(f"Gemini generation failed: {type(exc).__name__}") from exc

        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMProviderError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
        if not text:
            raise LLMProviderError("Gemini returned an empty response.")

        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return LLMResponse(text=text, model_name=self._model_name, latency_ms=latency_ms)
