"""Proactive registration capacity alert engine with deduplication and lifecycle management."""

from __future__ import annotations

import logging
import time
import uuid

from app.alerts.models import (
    AlertRecord,
    AlertStatus,
    AlertType,
    EvaluationSummary,
    build_deduplication_key,
    utc_now_iso,
)
from app.alerts.repository import AlertRepository
from app.alerts.rules import evaluate_capacity_rule
from app.database.connection import DatabaseError
from app.intelligence.sql_tools import SQLIntelligenceTools

logger = logging.getLogger(__name__)


class AlertEngine:
    """Evaluates live capacity metrics via SQLIntelligenceTools and persists deduplicated alerts."""

    def __init__(
        self,
        *,
        repository: AlertRepository,
        sql_tools: SQLIntelligenceTools | None,
        warning_threshold: float = 85.0,
        hysteresis_pct: float = 2.0,
    ) -> None:
        self._repository = repository
        self._sql_tools = sql_tools
        self._warning_threshold = warning_threshold
        self._hysteresis_pct = hysteresis_pct
        self._last_summary: EvaluationSummary | None = None

    @property
    def warning_threshold(self) -> float:
        return self._warning_threshold

    @property
    def last_summary(self) -> EvaluationSummary | None:
        return self._last_summary

    def evaluate_event_rows(self, rows: list[dict[str, object]]) -> EvaluationSummary:
        """Evaluate pre-fetched event capacity rows deterministically and update repository."""
        started = time.perf_counter()
        summary = EvaluationSummary(status="completed")

        for row in rows:
            try:
                rule_result = evaluate_capacity_rule(
                    event_id=row.get("event_id"),
                    event_name=row.get("event_name"),
                    registration_count=row.get("registration_count"),
                    capacity=row.get("capacity"),
                    threshold=self._warning_threshold,
                    hysteresis_pct=self._hysteresis_pct,
                )
            except Exception as exc:  # noqa: BLE001 — isolate per-event failures
                summary.event_errors.append(f"Row evaluation error: {type(exc).__name__}")
                logger.exception("Failed evaluating event row for capacity alert")
                continue

            if not rule_result.valid:
                summary.events_skipped_invalid += 1
                continue

            summary.events_evaluated += 1
            dedup_key = build_deduplication_key(
                rule_result.event_id, AlertType.REGISTRATION_APPROACHING_CAPACITY
            )
            existing = self._repository.find_open_by_deduplication_key(dedup_key)

            if rule_result.triggered:
                assert rule_result.utilisation_pct is not None
                assert rule_result.current_registration_count is not None
                assert rule_result.capacity is not None

                if existing is not None:
                    # Update metrics in place without creating a duplicate alert.
                    existing.current_utilisation = rule_result.utilisation_pct
                    existing.current_registration_count = rule_result.current_registration_count
                    existing.capacity = rule_result.capacity
                    existing.message = rule_result.message
                    existing.updated_at = utc_now_iso()
                    self._repository.save(existing)
                    summary.alerts_updated += 1
                else:
                    new_alert = AlertRecord(
                        alert_id=f"alert-{uuid.uuid4().hex[:12]}",
                        event_id=rule_result.event_id,
                        event_name=rule_result.event_name,
                        alert_type=AlertType.REGISTRATION_APPROACHING_CAPACITY,
                        threshold=self._warning_threshold,
                        current_utilisation=rule_result.utilisation_pct,
                        current_registration_count=rule_result.current_registration_count,
                        capacity=rule_result.capacity,
                        message=rule_result.message,
                        status=AlertStatus.ACTIVE,
                        deduplication_key=dedup_key,
                    )
                    self._repository.save(new_alert)
                    summary.alerts_created += 1
            elif rule_result.should_resolve and existing is not None:
                self._repository.update_status(existing.alert_id, AlertStatus.RESOLVED)
                summary.alerts_resolved += 1

        summary.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        self._last_summary = summary
        logger.info(
            "Alert evaluation completed: evaluated=%d created=%d updated=%d resolved=%d "
            "skipped=%d errors=%d duration_ms=%.2f",
            summary.events_evaluated,
            summary.alerts_created,
            summary.alerts_updated,
            summary.alerts_resolved,
            summary.events_skipped_invalid,
            len(summary.event_errors),
            summary.duration_ms,
        )
        return summary

    def run_evaluation(self) -> EvaluationSummary:
        """Fetch live capacity utilisation via SQLIntelligenceTools and evaluate alerts."""
        started = time.perf_counter()
        if self._sql_tools is None:
            summary = EvaluationSummary(
                status="database_unavailable",
                event_errors=["Neon PostgreSQL is not configured."],
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self._last_summary = summary
            return summary

        try:
            sql_result = self._sql_tools.get_capacity_utilisation()
        except DatabaseError as exc:
            logger.warning("Alert monitoring cycle skipped: database unavailable (%s)", exc)
            summary = EvaluationSummary(
                status="database_unavailable",
                event_errors=["Live database unavailable during monitoring cycle."],
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            self._last_summary = summary
            return summary

        return self.evaluate_event_rows(sql_result.rows)
