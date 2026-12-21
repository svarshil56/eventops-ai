"""Unit tests for Phase 6 alert calculation, deduplication, lifecycle, scheduler, and API."""

from __future__ import annotations

import threading
import time
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.alerts.engine import AlertEngine
from app.alerts.models import AlertStatus
from app.alerts.repository import InMemoryAlertRepository, InvalidAlertTransitionError
from app.alerts.rules import calculate_utilisation, evaluate_capacity_rule
from app.alerts.scheduler import MonitoringScheduler
from app.alerts.service import get_alert_repository
from app.core.config import Settings, get_settings
from app.database.connection import DatabaseError
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.main import create_app


class _StubExecutor:
    def __init__(self, rows: list[dict[str, Any]] | Exception) -> None:
        self._rows = rows

    def execute_readonly(
        self, _sql: str, _params: dict[str, Any] | None = None, *, limit: int = 100
    ) -> list[dict[str, Any]]:
        if isinstance(self._rows, Exception):
            raise self._rows
        return self._rows


def test_calculate_utilisation_edge_cases() -> None:
    assert calculate_utilisation(850, 1000) == 85.0
    assert calculate_utilisation(435, 500) == 87.0
    assert calculate_utilisation(800, 1000) == 80.0
    assert calculate_utilisation(10, 0) is None
    assert calculate_utilisation(10, None) is None
    assert calculate_utilisation(None, 500) is None
    assert calculate_utilisation(-5, 500) is None
    assert calculate_utilisation("bad", 500) is None
    assert calculate_utilisation(True, 500) is None


def test_rule_below_at_above_and_invalid() -> None:
    below = evaluate_capacity_rule(
        event_id="e1", event_name="A", registration_count=849, capacity=1000, threshold=85.0
    )
    assert below.valid and not below.triggered

    at = evaluate_capacity_rule(
        event_id="e1", event_name="A", registration_count=850, capacity=1000, threshold=85.0
    )
    assert at.valid and at.triggered and "85.00%" in at.message

    above = evaluate_capacity_rule(
        event_id="e1", event_name="A", registration_count=920, capacity=1000, threshold=85.0
    )
    assert above.valid and above.triggered

    invalid = evaluate_capacity_rule(
        event_id="e2", event_name="B", registration_count=10, capacity=0, threshold=85.0
    )
    assert not invalid.valid and not invalid.triggered


def test_deduplication_and_lifecycle_transitions() -> None:
    repo = InMemoryAlertRepository()
    engine = AlertEngine(
        repository=repo, sql_tools=None, warning_threshold=85.0, hysteresis_pct=2.0
    )

    # First run creates alert
    s1 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 850, "capacity": 1000}]
    )
    assert s1.alerts_created == 1
    assert len(repo.list_active()) == 1

    # Second run updates without duplicating
    s2 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 880, "capacity": 1000}]
    )
    assert s2.alerts_created == 0
    assert s2.alerts_updated == 1
    assert len(repo.list_active()) == 1
    alert = repo.list_active()[0]
    assert alert.current_registration_count == 880

    # Acknowledge keeps alert open (no duplicate created on next run)
    repo.update_status(alert.alert_id, AlertStatus.ACKNOWLEDGED)
    s3 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 900, "capacity": 1000}]
    )
    assert s3.alerts_created == 0
    assert s3.alerts_updated == 1

    # Hysteresis: 84% is within 2% band below 85% -> stays ACKNOWLEDGED
    s4 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 840, "capacity": 1000}]
    )
    assert s4.alerts_resolved == 0

    # Drop clearly below 83% -> auto-resolves, preserving history
    s5 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 800, "capacity": 1000}]
    )
    assert s5.alerts_resolved == 1
    assert len(repo.list_history()) == 1

    # Invalid transition from RESOLVED fails explicitly
    with pytest.raises(InvalidAlertTransitionError):
        repo.update_status(alert.alert_id, AlertStatus.ACTIVE)

    # Crossing threshold again after RESOLVED creates a fresh alert record
    s6 = engine.evaluate_event_rows(
        [{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 860, "capacity": 1000}]
    )
    assert s6.alerts_created == 1
    assert len(repo.list_all()) == 2


def test_engine_handles_db_unavailable_and_skips_invalid_rows() -> None:
    repo = InMemoryAlertRepository()
    engine = AlertEngine(
        repository=repo,
        sql_tools=SQLIntelligenceTools(_StubExecutor(DatabaseError("down"))),
    )
    summary = engine.run_evaluation()
    assert summary.status == "database_unavailable"

    ok_engine = AlertEngine(repository=repo, sql_tools=None)
    mixed = ok_engine.evaluate_event_rows(
        [
            {"event_id": "bad", "event_name": "Bad", "registration_count": 10, "capacity": 0},
            {"event_id": "ok", "event_name": "Good", "registration_count": 90, "capacity": 100},
        ]
    )
    assert mixed.events_skipped_invalid == 1
    assert mixed.events_evaluated == 1
    assert mixed.alerts_created == 1


def test_scheduler_prevents_overlapping_execution() -> None:
    class _SlowEngine(AlertEngine):
        def run_evaluation(self):
            time.sleep(0.15)
            return super().evaluate_event_rows([])

    scheduler = MonitoringScheduler(
        _SlowEngine(repository=InMemoryAlertRepository(), sql_tools=None),
        interval_minutes=15,
    )
    results: list[str] = []
    t1 = threading.Thread(target=lambda: results.append(scheduler.trigger_once().status))
    t1.start()
    time.sleep(0.03)
    overlap = scheduler.trigger_once()
    t1.join()

    assert overlap.status == "skipped_overlap"
    assert results == ["completed"]


def test_alerts_api_endpoints_and_auth() -> None:
    from app.core.auth import AuthenticatedUser, require_auth

    repo = InMemoryAlertRepository()
    engine = AlertEngine(repository=repo, sql_tools=None)
    engine.evaluate_event_rows(
        [{"event_id": "e1", "event_name": "SYNAPSE", "registration_count": 900, "capacity": 1000}]
    )
    alert_id = repo.list_active()[0].alert_id

    get_alert_repository.cache_clear()
    app = create_app()
    app.dependency_overrides[require_auth] = lambda: AuthenticatedUser(
        user_id="test-admin", role="admin"
    )
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="production",
        alert_admin_api_key="admin-secret",
        database_url=None,
    )
    # Seed shared repository for API assertions.
    get_alert_repository().save(repo.list_active()[0])
    client = TestClient(app)

    assert client.get("/api/alerts/health").status_code == 200
    assert len(client.get("/api/alerts/active").json()["alerts"]) == 1
    assert client.patch(f"/api/alerts/{alert_id}/acknowledge").json()["status"] == "ACKNOWLEDGED"
    assert client.patch(f"/api/alerts/{alert_id}/resolve").json()["status"] == "RESOLVED"
    assert len(client.get("/api/alerts/history").json()["alerts"]) == 1
    assert client.patch("/api/alerts/missing-id/acknowledge").status_code == 404
    assert client.post("/api/alerts/evaluate").status_code == 403
    get_alert_repository.cache_clear()
