"""Non-overlapping single-process monitoring scheduler (no Celery/Redis required)."""

from __future__ import annotations

import logging
import threading

from app.alerts.engine import AlertEngine
from app.alerts.models import EvaluationSummary

logger = logging.getLogger(__name__)


class MonitoringScheduler:
    """Runs AlertEngine periodically inside a single worker process without overlap.

    NOTE: This lock protects against overlapping runs within ONE process only.
    Multi-replica deployments require distributed coordination (e.g., PostgreSQL
    advisory locks).
    """

    def __init__(self, engine: AlertEngine, *, interval_minutes: int = 15) -> None:
        self._engine = engine
        self._interval_seconds = interval_minutes * 60
        self._run_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def interval_minutes(self) -> int:
        return self._interval_seconds // 60

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def trigger_once(self) -> EvaluationSummary:
        """Execute one evaluation cycle if no other cycle is currently running."""
        if not self._run_lock.acquire(blocking=False):
            logger.warning("Skipping alert evaluation cycle: previous run still active.")
            return EvaluationSummary(status="skipped_overlap")
        try:
            return self._engine.run_evaluation()
        finally:
            self._run_lock.release()

    def start(self) -> None:
        """Start the background monitoring thread."""
        if self.is_running:
            return
        self._stop_event.clear()

        def _loop() -> None:
            while not self._stop_event.is_set():
                self.trigger_once()
                self._stop_event.wait(self._interval_seconds)

        self._thread = threading.Thread(target=_loop, name="eventops-alert-monitor", daemon=True)
        self._thread.start()
        logger.info("Started alert monitoring worker (interval=%dm).", self.interval_minutes)

    def stop(self, timeout: float = 5.0) -> None:
        """Signal the background monitoring thread to exit cleanly."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None
