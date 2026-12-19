"""Hugging Face Inference API provider implementation (Phase 4)."""

from __future__ import annotations

import logging
import time

import httpx

from app.core.retry import retry_with_backoff
from app.rag.generation.base import LLMProviderError, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)

_HF_ROUTER_URL = "https://router.huggingface.co/v1/chat/completions"


class HuggingFaceInferenceProvider:
    """Calls a configured Hugging Face chat-completion model with timeouts and retries.

    Reuses a single HTTP client rather than re-initializing per request.
    Never logs credentials or full prompt text.
    """

    def __init__(
        self,
        *,
        api_token: str,
        model_name: str,
        timeout_seconds: float = 30.0,
        retry_attempts: int = 2,
        retry_base_delay_seconds: float = 0.5,
        endpoint_url: str = _HF_ROUTER_URL,
        http_client: httpx.Client | None = None,
    ) -> None:
        if not api_token or not model_name:
            raise LLMProviderError("Hugging Face api_token and model_name are required.")
        self._api_token = api_token
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds
        self._endpoint_url = endpoint_url
        self._client = http_client or httpx.Client(timeout=timeout_seconds)

    @property
    def model_name(self) -> str:
        return self._model_name

    def _call_api(self, payload: dict[str, object]) -> httpx.Response:
        headers = {
            "Authorization": f"Bearer {self._api_token}",
            "Content-Type": "application/json",
        }
        try:
            response = self._client.post(
                self._endpoint_url,
                headers=headers,
                json=payload,
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
            return response
        except httpx.TimeoutException as exc:
            raise TimeoutError(f"LLM request timed out after {self._timeout_seconds}s") from exc
        except httpx.ConnectError as exc:
            raise ConnectionError("Unable to reach Hugging Face inference endpoint") from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            raise LLMProviderError(f"LLM provider returned HTTP {status_code}.") from exc

    def generate(self, request: LLMRequest) -> LLMResponse:
        payload: dict[str, object] = {
            "model": self._model_name,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
        }

        started = time.perf_counter()
        try:
            response = retry_with_backoff(
                lambda: self._call_api(payload),
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="huggingface_generate",
            )
        except (TimeoutError, ConnectionError) as exc:
            raise LLMProviderError(str(exc)) from exc

        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        try:
            body = response.json()
            text = str(body["choices"][0]["message"]["content"]).strip()
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError("Malformed response from LLM provider.") from exc

        if not text:
            raise LLMProviderError("LLM provider returned an empty response.")

        logger.info(
            "LLM generation complete: model='%s' latency_ms=%.2f",
            self._model_name,
            latency_ms,
        )
        return LLMResponse(text=text, model_name=self._model_name, latency_ms=latency_ms)
