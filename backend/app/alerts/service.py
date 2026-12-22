"""Process-scoped alert subsystem wiring (reuses SQLIntelligenceTools)."""

from __future__ import annotations

from functools import lru_cache

from app.alerts.engine import AlertEngine
from app.alerts.postgres_repository import PostgresAlertRepository
from app.alerts.repository import AlertRepository, InMemoryAlertRepository
from app.alerts.scheduler import MonitoringScheduler
from app.core.config import Settings, get_settings
from app.database.connection import DatabaseError
from app.intelligence.service import build_sql_tools


@lru_cache
def get_alert_repository() -> AlertRepository:
    """Use shared application state when configured."""
    settings = get_settings()
    if settings.state_database_url:
        return PostgresAlertRepository(settings)
    return InMemoryAlertRepository()


def build_alert_engine(settings: Settings) -> AlertEngine:
    """Construct AlertEngine reusing SQLIntelligenceTools (never duplicates DB connections)."""
    try:
        sql_tools = build_sql_tools(settings)
    except DatabaseError:
        sql_tools = None
    return AlertEngine(
        repository=get_alert_repository(),
        sql_tools=sql_tools,
        warning_threshold=settings.registration_warning_threshold,
        hysteresis_pct=settings.alert_hysteresis_pct,
    )


@lru_cache
def get_monitoring_scheduler() -> MonitoringScheduler:
    settings = get_settings()
    return MonitoringScheduler(
        engine=build_alert_engine(settings),
        interval_minutes=settings.alert_monitor_interval_minutes,
    )
