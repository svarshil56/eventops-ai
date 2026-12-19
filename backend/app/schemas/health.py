"""Health check response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Structured response returned by GET /health."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    timestamp: datetime
    phase: str = "phase-0-foundation"
