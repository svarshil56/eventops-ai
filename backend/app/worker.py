"""Durable ingestion and alert worker. Run separately from the API process."""

import argparse
import logging
import tempfile
import time
from pathlib import Path
from threading import Event, Thread

from app.alerts.models import EvaluationSummary
from app.alerts.service import build_alert_engine
from app.core.config import Settings, get_settings
from app.core.deployment import validate_deployment
from app.core.logging import configure_logging
from app.core.state_store import PostgresStateStore
from app.rag.ingestion.postgres_jobs import PostgresUploadQueue
from app.rag.service import build_ingestion_pipeline

logger = logging.getLogger(__name__)


def run_coordinated_evaluation(
    settings: Settings, *, force: bool = False
) -> EvaluationSummary | None:
    state = PostgresStateStore(settings, f"monitor:{settings.active_vector_namespace}")
    with state.try_lock(state.scope) as acquired:
        if not acquired:
            return EvaluationSummary(status="skipped_overlap")
        previous = state.get("last_run") or {}
        if (
            not force
            and time.time() - previous.get("timestamp", 0)
            < settings.alert_monitor_interval_minutes * 60
        ):
            return None
        result = build_alert_engine(settings).run_evaluation()
        state.put_many(
            {
                "last_run": {
                    "timestamp": time.time(),
                    "status": result.status,
                    "executed_at": result.executed_at,
                }
            }
        )
        return result


def monitoring_is_running(settings: Settings) -> bool:
    if not settings.state_database_url:
        return False
    state = PostgresStateStore(settings, f"monitor:{settings.active_vector_namespace}")
    heartbeat = state.get("heartbeat") or {}
    return time.time() - heartbeat.get("timestamp", 0) < 90


def process_next_upload(settings: Settings) -> bool:
    state = PostgresStateStore(settings, f"ingestion:{settings.active_vector_namespace}")
    queue = PostgresUploadQueue(settings)
    with state.try_lock(state.scope) as acquired:
        if not acquired:
            return False
        claimed = queue.claim()
        if not claimed:
            return False
        job, content = claimed
        try:
            with tempfile.TemporaryDirectory(prefix="saarthi-ingest-") as directory:
                path = Path(directory) / job.filename
                path.write_bytes(content)
                report = build_ingestion_pipeline(settings).ingest_file(
                    path, input_root=path.parent
                )
            if report.documents_failed:
                queue.finish(job.job_id, error="Document ingestion failed.")
            else:
                queue.finish(job.job_id, chunks=report.chunks_generated)
        except Exception as exc:  # noqa: BLE001 — report failure without exposing credentials
            logger.error("Upload %s failed: %s", job.job_id, type(exc).__name__)
            queue.finish(job.job_id, error="Document ingestion failed.")
        return True


def _heartbeat(state: PostgresStateStore, stop: Event) -> None:
    while not stop.is_set():
        try:
            state.put_many({"heartbeat": {"timestamp": time.time()}})
        except Exception as exc:  # noqa: BLE001 — retry without exposing connection details
            logger.error("Worker heartbeat failed: %s", type(exc).__name__)
        stop.wait(15)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SAARTHI durable worker.")
    parser.add_argument("--once", action="store_true", help="Run one polling cycle and exit.")
    args = parser.parse_args()
    settings = get_settings()
    validate_deployment(settings, role="worker")
    configure_logging(debug=False)
    state = PostgresStateStore(settings, f"monitor:{settings.active_vector_namespace}")
    stop = Event()
    heartbeat = Thread(target=_heartbeat, args=(state, stop), daemon=True)
    heartbeat.start()
    try:
        while True:
            try:
                run_coordinated_evaluation(settings)
                process_next_upload(settings)
            except Exception as exc:  # noqa: BLE001 — retry on the next poll
                logger.error("Worker cycle failed: %s", type(exc).__name__)
                if args.once:
                    raise
            if args.once:
                break
            time.sleep(5)
    finally:
        stop.set()
        heartbeat.join(timeout=6)


if __name__ == "__main__":
    main()
