"""API routes for EventOps AI proactive registration capacity alerts."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Header, HTTPException, status

from app.alerts.models import AlertRecord, AlertStatus
from app.alerts.repository import AlertNotFoundError, InvalidAlertTransitionError
from app.alerts.schemas import (
    AlertListResponse,
    AlertSchema,
    AlertsHealthResponse,
    EvaluationSummarySchema,
)
from app.alerts.service import (
    build_alert_engine,
    get_alert_repository,
    get_monitoring_scheduler,
)
from app.api.dependencies import SettingsDep

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


def _to_schema(alert: AlertRecord) -> AlertSchema:
    return AlertSchema(
        alert_id=alert.alert_id,
        event_id=alert.event_id,
        event_name=alert.event_name,
        alert_type=alert.alert_type.value,
        threshold=alert.threshold,
        current_utilisation=alert.current_utilisation,
        current_registration_count=alert.current_registration_count,
        capacity=alert.capacity,
        message=alert.message,
        status=alert.status.value,
        deduplication_key=alert.deduplication_key,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )


def _db_configured(settings: SettingsDep) -> bool:
    return bool(settings.database_url and settings.database_url.get_secret_value())


def _verify_admin_access(settings: SettingsDep, x_admin_api_key: str | None) -> None:
    configured = (
        settings.alert_admin_api_key.get_secret_value()
        if settings.alert_admin_api_key
        else (
            settings.rag_admin_api_key.get_secret_value() if settings.rag_admin_api_key else ""
        )
    )
    if configured:
        if not x_admin_api_key or not secrets.compare_digest(x_admin_api_key, configured):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing admin API key.",
            )
        return
    if settings.app_env != "development":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manual alert evaluation requires an admin API key outside development.",
        )


@router.get("/health", response_model=AlertsHealthResponse, summary="Alert subsystem health")
def alerts_health(settings: SettingsDep) -> AlertsHealthResponse:
    repo = get_alert_repository()
    scheduler = get_monitoring_scheduler()
    engine = build_alert_engine(settings)
    last = engine.last_summary
    db_ok = _db_configured(settings)
    return AlertsHealthResponse(
        status="ok" if db_ok else "database_unavailable",
        database_configured=db_ok,
        warning_threshold=settings.registration_warning_threshold,
        monitor_interval_minutes=settings.alert_monitor_interval_minutes,
        scheduler_running=scheduler.is_running,
        active_alert_count=len(repo.list_active()),
        last_evaluation_status=last.status if last else None,
        last_evaluation_at=last.executed_at if last else None,
    )


@router.get("", response_model=AlertListResponse, summary="List all alert records")
def list_alerts(settings: SettingsDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in get_alert_repository().list_all()],
        monitoring_status="ready" if db_ok else "database_unavailable",
        database_configured=db_ok,
    )


@router.get("/active", response_model=AlertListResponse, summary="List active alerts")
def list_active_alerts(settings: SettingsDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in get_alert_repository().list_active()],
        monitoring_status="ready" if db_ok else "database_unavailable",
        database_configured=db_ok,
    )


@router.get("/history", response_model=AlertListResponse, summary="List historical alerts")
def list_alert_history(settings: SettingsDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in get_alert_repository().list_history()],
        monitoring_status="ready" if db_ok else "database_unavailable",
        database_configured=db_ok,
    )


@router.patch("/{alert_id}/acknowledge", response_model=AlertSchema, summary="Acknowledge alert")
def acknowledge_alert(alert_id: str) -> AlertSchema:
    repo = get_alert_repository()
    try:
        updated = repo.update_status(alert_id, AlertStatus.ACKNOWLEDGED)
    except AlertNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidAlertTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _to_schema(updated)


@router.patch("/{alert_id}/resolve", response_model=AlertSchema, summary="Resolve alert")
def resolve_alert(alert_id: str) -> AlertSchema:
    repo = get_alert_repository()
    try:
        updated = repo.update_status(alert_id, AlertStatus.RESOLVED)
    except AlertNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidAlertTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _to_schema(updated)


@router.post(
    "/evaluate",
    response_model=EvaluationSummarySchema,
    summary="Manually trigger registration capacity evaluation",
)
def manual_evaluate_alerts(
    settings: SettingsDep,
    x_admin_api_key: str | None = Header(default=None),
) -> EvaluationSummarySchema:
    _verify_admin_access(settings, x_admin_api_key)
    summary = build_alert_engine(settings).run_evaluation()
    return EvaluationSummarySchema(
        status=summary.status,
        events_evaluated=summary.events_evaluated,
        alerts_created=summary.alerts_created,
        alerts_updated=summary.alerts_updated,
        alerts_resolved=summary.alerts_resolved,
        events_skipped_invalid=summary.events_skipped_invalid,
        event_errors=summary.event_errors,
        executed_at=summary.executed_at,
        duration_ms=summary.duration_ms,
    )
