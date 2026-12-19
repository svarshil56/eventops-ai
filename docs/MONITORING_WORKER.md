# Monitoring Worker (Phase 6)

Implemented in `backend/app/alerts/scheduler.py` using a lightweight Python daemon thread (no Celery/Redis).

- Default interval: `ALERT_MONITOR_INTERVAL_MINUTES=15`.
- Non-overlapping execution within a single worker process via `threading.Lock(blocking=False)`.
- Individual event errors are isolated and logged without stopping the monitoring cycle.
- Database unavailability returns `status="database_unavailable"` cleanly.
- **Multi-instance note:** Single-process lock does **not** coordinate across multiple replicas. Add distributed coordination (e.g., PostgreSQL advisory locks) before running multiple worker instances.
