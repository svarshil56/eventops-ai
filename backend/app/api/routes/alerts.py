"""API routes for SAARTHI proactive registration capacity alerts."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, status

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
from app.core.auth import CurrentUserDep, OperatorDep, require_operator

router = APIRouter(prefix="/api/alerts", tags=["alerts"], dependencies=[Depends(require_operator)])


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


def _active_repo(settings: SettingsDep):
    if settings.demo_mode:
        from app.demo.environment import get_demo_environment

        return get_demo_environment().alert_repository
    return get_alert_repository()


def _active_engine(settings: SettingsDep):
    if settings.demo_mode:
        from app.demo.environment import get_demo_environment

        return get_demo_environment().alert_engine
    return build_alert_engine(settings)


def _db_configured(settings: SettingsDep) -> bool:
    if settings.demo_mode:
        return True
    return bool(settings.database_url and settings.database_url.get_secret_value())


def _verify_admin_access(settings: SettingsDep, x_admin_api_key: str | None) -> None:
    configured = (
        settings.alert_admin_api_key.get_secret_value()
        if settings.alert_admin_api_key
        else (settings.rag_admin_api_key.get_secret_value() if settings.rag_admin_api_key else "")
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
def alerts_health(settings: SettingsDep, _user: OperatorDep) -> AlertsHealthResponse:
    repo = _active_repo(settings)
    scheduler = get_monitoring_scheduler()
    engine = _active_engine(settings)
    last = engine.last_summary
    db_ok = _db_configured(settings)
    if settings.state_database_url:
        from app.core.state_store import PostgresStateStore
        from app.worker import monitoring_is_running

        running = monitoring_is_running(settings)
        last_run = (
            PostgresStateStore(settings, f"monitor:{settings.active_vector_namespace}").get(
                "last_run"
            )
            or {}
        )
    else:
        running = scheduler.is_running
        last_run = {}
    return AlertsHealthResponse(
        status="demo_mode" if settings.demo_mode else ("ok" if db_ok else "database_unavailable"),
        database_configured=db_ok,
        warning_threshold=settings.registration_warning_threshold,
        monitor_interval_minutes=settings.alert_monitor_interval_minutes,
        scheduler_running=running,
        active_alert_count=len(repo.list_active()),
        last_evaluation_status=last_run.get("status")
        if last_run
        else (last.status if last else None),
        last_evaluation_at=last_run.get("executed_at")
        if last_run
        else (last.executed_at if last else None),
    )


@router.get("", response_model=AlertListResponse, summary="List all alert records")
def list_alerts(settings: SettingsDep, _user: CurrentUserDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in _active_repo(settings).list_all()],
        monitoring_status="demo_mode"
        if settings.demo_mode
        else ("ready" if db_ok else "database_unavailable"),
        database_configured=db_ok,
    )


@router.get("/active", response_model=AlertListResponse, summary="List active alerts")
def list_active_alerts(settings: SettingsDep, _user: CurrentUserDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in _active_repo(settings).list_active()],
        monitoring_status="demo_mode"
        if settings.demo_mode
        else ("ready" if db_ok else "database_unavailable"),
        database_configured=db_ok,
    )


@router.get("/history", response_model=AlertListResponse, summary="List historical alerts")
def list_alert_history(settings: SettingsDep, _user: CurrentUserDep) -> AlertListResponse:
    db_ok = _db_configured(settings)
    return AlertListResponse(
        alerts=[_to_schema(a) for a in _active_repo(settings).list_history()],
        monitoring_status="demo_mode"
        if settings.demo_mode
        else ("ready" if db_ok else "database_unavailable"),
        database_configured=db_ok,
    )


@router.patch("/{alert_id}/acknowledge", response_model=AlertSchema, summary="Acknowledge alert")
def acknowledge_alert(alert_id: str, settings: SettingsDep, _user: CurrentUserDep) -> AlertSchema:
    repo = _active_repo(settings)
    try:
        updated = repo.update_status(alert_id, AlertStatus.ACKNOWLEDGED)
    except AlertNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidAlertTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _to_schema(updated)


@router.patch("/{alert_id}/resolve", response_model=AlertSchema, summary="Resolve alert")
def resolve_alert(alert_id: str, settings: SettingsDep, _user: CurrentUserDep) -> AlertSchema:
    repo = _active_repo(settings)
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
    _user: CurrentUserDep,
    x_admin_api_key: str | None = Header(default=None),
) -> EvaluationSummarySchema:
    _verify_admin_access(settings, x_admin_api_key)
    if settings.state_database_url:
        from app.worker import run_coordinated_evaluation

        summary = run_coordinated_evaluation(settings, force=True)
        assert summary is not None
    else:
        summary = _active_engine(settings).run_evaluation()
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
