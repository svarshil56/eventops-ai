"""Pydantic request/response schemas for proactive registration capacity alerts."""

from pydantic import BaseModel, Field


class AlertSchema(BaseModel):
    """Serialized alert record returned by /api/alerts endpoints."""

    alert_id: str
    event_id: str
    event_name: str
    alert_type: str
    threshold: float
    current_utilisation: float
    current_registration_count: int
    capacity: int
    message: str
    status: str
    deduplication_key: str
    created_at: str
    updated_at: str


class AlertListResponse(BaseModel):
    """List wrapper including database readiness status for honest empty-state UI."""

    alerts: list[AlertSchema]
    monitoring_status: str
    database_configured: bool


class EvaluationSummarySchema(BaseModel):
    """Response returned by POST /api/alerts/evaluate."""

    status: str
    events_evaluated: int
    alerts_created: int
    alerts_updated: int
    alerts_resolved: int
    events_skipped_invalid: int
    event_errors: list[str] = Field(default_factory=list)
    executed_at: str
    duration_ms: float


class AlertsHealthResponse(BaseModel):
    """Health and configuration status for the monitoring subsystem."""

    status: str
    database_configured: bool
    warning_threshold: float
    monitor_interval_minutes: int
    scheduler_running: bool
    active_alert_count: int
    last_evaluation_status: str | None = None
    last_evaluation_at: str | None = None
