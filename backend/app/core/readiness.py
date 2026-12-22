"""Bounded, cached dependency checks for the deployment readiness endpoint."""

import logging
from threading import Lock
from time import monotonic

from app.core.config import Settings
from app.core.state_store import PostgresStateStore
from app.rag.service import _resolve_repo_path, build_vector_store

logger = logging.getLogger(__name__)
_lock = Lock()
_cached: tuple[float, bool] | None = None


def check_readiness(settings: Settings) -> bool:
    """Cache probes briefly to avoid turning health checks into dependency load."""
    global _cached
    with _lock:
        now = monotonic()
        if _cached and now - _cached[0] < 15:
            return _cached[1]
        ready = _check_dependencies(settings)
        _cached = (monotonic(), ready)
        return ready


def _check_dependencies(settings: Settings) -> bool:
    if not settings.database_url or not settings.vector_store_configured:
        return False
    if settings.embedding_provider == "gemini" and not settings.gemini_api_key:
        return False
    try:
        import psycopg

        with psycopg.connect(settings.database_url.get_secret_value(), connect_timeout=3) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SET LOCAL statement_timeout = '3s'")
            conn.execute("SELECT 1").fetchone()
        if not build_vector_store(settings, settings.embedding_dimension).health_check():
            return False
        if settings.state_database_url:
            state = PostgresStateStore(settings, f"chunks:{settings.active_vector_namespace}")
            with state.connect() as conn:
                row = conn.execute(
                    "SELECT EXISTS(SELECT 1 FROM saarthi_state WHERE scope=%s), "
                    "to_regclass('saarthi_upload_jobs') IS NOT NULL",
                    (state.scope,),
                ).fetchone()
            return bool(row and all(row))
        path = _resolve_repo_path(settings.rag_chunk_store_path)
        return path.is_file() and path.stat().st_size > 2
    except Exception as exc:  # noqa: BLE001 — readiness must fail closed
        logger.warning("Dependency readiness check failed: %s", type(exc).__name__)
        return False
