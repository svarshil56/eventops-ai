"""Persistent application-owned alert records with atomic status transitions."""

from dataclasses import asdict
from typing import Any

from psycopg.types.json import Jsonb

from app.alerts.models import AlertRecord, AlertStatus, AlertType, utc_now_iso
from app.alerts.repository import AlertNotFoundError, InvalidAlertTransitionError
from app.core.config import Settings
from app.core.state_store import PostgresStateStore


def _record(data: dict[str, Any]) -> AlertRecord:
    return AlertRecord(
        **{
            **data,
            "alert_type": AlertType(data["alert_type"]),
            "status": AlertStatus(data["status"]),
        }
    )


class PostgresAlertRepository:
    def __init__(self, settings: Settings) -> None:
        self._store = PostgresStateStore(settings, f"alerts:{settings.active_vector_namespace}")

    def list_all(self) -> list[AlertRecord]:
        return sorted(
            (_record(v) for v in self._store.items().values()),
            key=lambda a: a.created_at,
            reverse=True,
        )

    def list_active(self) -> list[AlertRecord]:
        return [a for a in self.list_all() if a.status == AlertStatus.ACTIVE]

    def list_history(self) -> list[AlertRecord]:
        return [a for a in self.list_all() if a.status != AlertStatus.ACTIVE]

    def get(self, alert_id: str) -> AlertRecord | None:
        data = self._store.get(alert_id)
        return _record(data) if data else None

    def find_open_by_deduplication_key(self, key: str) -> AlertRecord | None:
        return next(
            (
                a
                for a in self.list_all()
                if a.deduplication_key == key and a.status != AlertStatus.RESOLVED
            ),
            None,
        )

    def save(self, alert: AlertRecord) -> AlertRecord:
        # Preserve a concurrent acknowledgement or resolution when refreshing metrics.
        with self._store.connect() as conn:
            conn.execute(
                "INSERT INTO saarthi_state(scope,key,payload) VALUES (%s,%s,%s) "
                "ON CONFLICT(scope,key) DO UPDATE SET payload=EXCLUDED.payload || "
                "jsonb_build_object('status', saarthi_state.payload->'status'), updated_at=now()",
                (self._store.scope, alert.alert_id, Jsonb(asdict(alert))),
            )
        return alert

    def update_status(self, alert_id: str, new_status: AlertStatus) -> AlertRecord:
        allowed = {
            AlertStatus.ACTIVE: {AlertStatus.ACKNOWLEDGED, AlertStatus.RESOLVED},
            AlertStatus.ACKNOWLEDGED: {AlertStatus.RESOLVED},
            AlertStatus.RESOLVED: set(),
        }
        with self._store.connect() as conn:
            row = conn.execute(
                "SELECT payload FROM saarthi_state WHERE scope=%s AND key=%s FOR UPDATE",
                (self._store.scope, alert_id),
            ).fetchone()
            if not row:
                raise AlertNotFoundError(f"Alert '{alert_id}' not found.")
            alert = _record(row[0])
            if new_status not in allowed[alert.status]:
                raise InvalidAlertTransitionError("Invalid alert status transition.")
            alert.status = new_status
            alert.updated_at = utc_now_iso()
            conn.execute(
                "UPDATE saarthi_state SET payload=%s, updated_at=now() WHERE scope=%s AND key=%s",
                (Jsonb(asdict(alert)), self._store.scope, alert_id),
            )
        return alert
