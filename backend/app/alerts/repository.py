"""Alert persistence repository interface and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from app.alerts.models import AlertRecord, AlertStatus, utc_now_iso


class AlertNotFoundError(Exception):
    """Raised when attempting to update a non-existent alert_id."""


class InvalidAlertTransitionError(Exception):
    """Raised when attempting an invalid alert lifecycle transition."""


class AlertRepository(Protocol):
    """Persistence contract isolating EventOps AI alerts from platform operational tables."""

    def list_all(self) -> list[AlertRecord]: ...

    def list_active(self) -> list[AlertRecord]: ...

    def list_history(self) -> list[AlertRecord]: ...

    def get(self, alert_id: str) -> AlertRecord | None: ...

    def find_open_by_deduplication_key(self, key: str) -> AlertRecord | None: ...

    def save(self, alert: AlertRecord) -> AlertRecord: ...

    def update_status(self, alert_id: str, new_status: AlertStatus) -> AlertRecord: ...


class InMemoryAlertRepository:
    """Thread-safe-for-single-process in-memory repository preserving alert history."""

    def __init__(self) -> None:
        self._records: dict[str, AlertRecord] = {}

    def list_all(self) -> list[AlertRecord]:
        return sorted(self._records.values(), key=lambda a: a.created_at, reverse=True)

    def list_active(self) -> list[AlertRecord]:
        return [a for a in self.list_all() if a.status == AlertStatus.ACTIVE]

    def list_history(self) -> list[AlertRecord]:
        return [
            a
            for a in self.list_all()
            if a.status in (AlertStatus.ACKNOWLEDGED, AlertStatus.RESOLVED)
        ]

    def get(self, alert_id: str) -> AlertRecord | None:
        return self._records.get(alert_id)

    def find_open_by_deduplication_key(self, key: str) -> AlertRecord | None:
        """Return existing ACTIVE or ACKNOWLEDGED alert for deduplication key."""
        for alert in self._records.values():
            if alert.deduplication_key == key and alert.status in (
                AlertStatus.ACTIVE,
                AlertStatus.ACKNOWLEDGED,
            ):
                return alert
        return None

    def save(self, alert: AlertRecord) -> AlertRecord:
        self._records[alert.alert_id] = alert
        return alert

    def update_status(self, alert_id: str, new_status: AlertStatus) -> AlertRecord:
        alert = self._records.get(alert_id)
        if alert is None:
            raise AlertNotFoundError(f"Alert '{alert_id}' not found.")

        allowed: dict[AlertStatus, set[AlertStatus]] = {
            AlertStatus.ACTIVE: {AlertStatus.ACKNOWLEDGED, AlertStatus.RESOLVED},
            AlertStatus.ACKNOWLEDGED: {AlertStatus.RESOLVED},
            AlertStatus.RESOLVED: set(),
        }
        if new_status not in allowed[alert.status]:
            raise InvalidAlertTransitionError(
                f"Cannot transition alert from {alert.status.value} to {new_status.value}."
            )

        alert.status = new_status
        alert.updated_at = utc_now_iso()
        return alert
