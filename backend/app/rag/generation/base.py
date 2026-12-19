"""Provider-independent LLM interface and response models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class LLMProviderError(Exception):
    """Raised on LLM configuration, timeout, network, or malformed-response failures."""


@dataclass(frozen=True)
class LLMRequest:
    """Structured prompt request passed to an LLMProvider."""

    system_prompt: str
    user_prompt: str
    temperature: float = 0.1
    max_output_tokens: int = 512


@dataclass(frozen=True)
class LLMResponse:
    """Raw text response returned by an LLMProvider."""

    text: str
    model_name: str
    latency_ms: float


class LLMProvider(Protocol):
    """Abstract contract decoupling generation logic from any specific LLM vendor."""

    @property
    def model_name(self) -> str: ...

    def generate(self, request: LLMRequest) -> LLMResponse: ...
