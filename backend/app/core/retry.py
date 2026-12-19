"""Controlled retry with exponential backoff for transient external failures."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def retry_with_backoff(
    operation: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay_seconds: float = 0.5,
    retryable_exceptions: tuple[type[BaseException], ...] = (ConnectionError, TimeoutError),
    operation_name: str = "external_call",
) -> T:
    """Execute `operation` with bounded exponential backoff on retryable errors.

    Non-retryable exceptions (such as validation or auth errors) propagate immediately.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1.")

    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except retryable_exceptions as exc:
            last_exc = exc
            if attempt == max_attempts:
                logger.error(
                    "Operation '%s' failed after %d/%d attempts: %s",
                    operation_name,
                    attempt,
                    max_attempts,
                    type(exc).__name__,
                )
                raise
            delay = base_delay_seconds * (2 ** (attempt - 1))
            logger.warning(
                "Transient error in '%s' (attempt %d/%d): %s; retrying in %.2fs",
                operation_name,
                attempt,
                max_attempts,
                type(exc).__name__,
                delay,
            )
            if delay > 0:
                time.sleep(delay)

    assert last_exc is not None  # pragma: no cover
    raise last_exc
