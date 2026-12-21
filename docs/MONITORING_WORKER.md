# Monitoring Worker

The single-process scheduler implementation in `backend/app/alerts/scheduler.py` uses a lightweight Python daemon thread (no Celery/Redis).

- Default interval: `ALERT_MONITOR_INTERVAL_MINUTES=15`.
- Non-overlapping execution within a single worker process via `threading.Lock(blocking=False)`.
- Individual event errors are isolated and logged without stopping the monitoring cycle.
- Database unavailability returns `status="database_unavailable"` cleanly.
- **Multi-instance note:** Single-process lock does **not** coordinate across multiple replicas. Add distributed coordination (e.g., PostgreSQL advisory locks) before running multiple worker instances.
- **Current startup behavior:** The FastAPI application does not call `MonitoringScheduler.start()`. The scheduler is therefore idle unless started explicitly by another caller; `GET /api/alerts/health` reports its runtime state.
- **Current data limitation:** The capacity query returns null capacity because the live event schema has no authoritative capacity source, so scheduled/manual live evaluation skips events.
