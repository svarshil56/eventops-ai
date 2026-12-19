"""Alert domain models, statuses, and deterministic deduplication identity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class AlertType(StrEnum):
    """MVP supports exactly one alert category."""

    REGISTRATION_APPROACHING_CAPACITY = "REGISTRATION_APPROACHING_CAPACITY"


class AlertStatus(StrEnum):
    """Simple, predictable alert lifecycle."""

    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def build_deduplication_key(event_id: str, alert_type: AlertType) -> str:
    """Stable identity key preventing duplicate active/acknowledged alerts per event & rule."""
    return f"{alert_type.value}::{event_id}"


@dataclass
class AlertRecord:
    """Persisted EventOps AI alert record (separate from platform operational tables)."""

    alert_id: str
    event_id: str
    event_name: str
    alert_type: AlertType
    threshold: float
    current_utilisation: float
    current_registration_count: int
    capacity: int
    message: str
    status: AlertStatus
    deduplication_key: str
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)


@dataclass
class EvaluationSummary:
    """Result summary emitted after a single monitoring evaluation cycle."""

    status: str  # "completed" | "database_unavailable" | "skipped_overlap"
    events_evaluated: int = 0
    alerts_created: int = 0
    alerts_updated: int = 0
    alerts_resolved: int = 0
    events_skipped_invalid: int = 0
    event_errors: list[str] = field(default_factory=list)
    executed_at: str = field(default_factory=utc_now_iso)
    duration_ms: float = 0.0
