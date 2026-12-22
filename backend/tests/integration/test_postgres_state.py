"""Run only against an explicitly supplied disposable PostgreSQL database."""

import os
import uuid
from pathlib import Path

import psycopg
import pytest

from app.alerts.models import AlertRecord, AlertStatus, AlertType
from app.alerts.postgres_repository import PostgresAlertRepository
from app.alerts.repository import InvalidAlertTransitionError
from app.core.config import Settings
from app.core.state_store import PostgresStateStore
from app.rag.ingestion.postgres_jobs import PostgresUploadQueue
from app.rag.models import ChunkRecord
from app.rag.vector_store.postgres_chunk_store import PostgresChunkStore


@pytest.fixture
def state_settings():
    url = os.environ.get("SAARTHI_TEST_STATE_DATABASE_URL")
    if not url:
        pytest.skip("Disposable PostgreSQL URL not configured")
    migration = Path(__file__).resolve().parents[2] / "migrations/001_application_state.sql"
    with psycopg.connect(url) as conn:
        conn.execute(migration.read_text(encoding="utf-8"))
    namespace = f"test-{uuid.uuid4().hex}"
    settings = Settings(_env_file=None, state_database_url=url, qdrant_namespace=namespace)
    yield settings
    with psycopg.connect(url) as conn:
        conn.execute("DELETE FROM saarthi_state WHERE scope LIKE %s", (f"%:{namespace}",))
        conn.execute("DELETE FROM saarthi_upload_jobs WHERE namespace=%s", (namespace,))


def test_shared_chunks_locks_and_alerts(state_settings: Settings) -> None:
    store = PostgresChunkStore(state_settings)
    chunk = ChunkRecord(
        "chunk-1", "doc-1", "rules.md", "rulebook", 0, 1, 1, "Teams register.", 2, "rules.md"
    )
    store.put_many([chunk])
    assert store.get_many(["chunk-1"])["chunk-1"]["text"] == "Teams register."
    assert len(store.all_records()) == 1
    state = PostgresStateStore(state_settings, "test-lock")
    with state.try_lock(state_settings.active_vector_namespace) as first:
        with state.try_lock(state_settings.active_vector_namespace) as second:
            assert first and not second
    alerts = PostgresAlertRepository(state_settings)
    alert = AlertRecord(
        "alert-1",
        "event-1",
        "Relay",
        AlertType.REGISTRATION_APPROACHING_CAPACITY,
        85,
        90,
        90,
        100,
        "Capacity warning",
        AlertStatus.ACTIVE,
        "key-1",
    )
    alerts.save(alert)
    assert (
        alerts.update_status("alert-1", AlertStatus.ACKNOWLEDGED).status == AlertStatus.ACKNOWLEDGED
    )
    alerts.save(alert)
    assert alerts.get("alert-1").status == AlertStatus.ACKNOWLEDGED
    alerts.update_status("alert-1", AlertStatus.RESOLVED)
    with pytest.raises(InvalidAlertTransitionError):
        alerts.update_status("alert-1", AlertStatus.ACTIVE)
    store.delete_by_ids(["chunk-1"])
    assert store.get("chunk-1") is None


def test_queue_persists_and_claims_once(state_settings: Settings) -> None:
    queue = PostgresUploadQueue(state_settings)
    job = queue.enqueue("rules.md", b"# Rules\nRegister online.")
    assert queue.get(job.job_id).status == "queued"
    claimed, content = queue.claim()
    assert claimed.job_id == job.job_id and content.startswith(b"# Rules")
    assert queue.claim() is None
    queue.finish(job.job_id, chunks=2)
    assert queue.get(job.job_id).chunks_created == 2
    assert queue.get(job.job_id).status == "completed"
