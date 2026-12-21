# Capacity Alert Engine

The engine supports one rule: `REGISTRATION_APPROACHING_CAPACITY`. It evaluates rows supplied to `AlertEngine.evaluate_event_rows()` or fetches them through `SQLIntelligenceTools.get_capacity_utilisation()`.

```text
Read-only Neon query
        |
        v
Registration count + capacity
        |
        v
Threshold / hysteresis rule (default 85% / 2%)
        |
        v
Deduplication and lifecycle updates
        |
        v
InMemoryAlertRepository
```

## Current behavior and limits

- The event schema has no authoritative capacity field. The registered capacity query returns `NULL` for capacity and utilisation, and the engine skips those rows; live database evaluation therefore cannot create real capacity alerts.
- Alert records are stored in the process-local `InMemoryAlertRepository`; they are not persisted to Neon and are lost on restart.
- The repository, engine, and single-process scheduler implementations exist, but the application startup does not start the monitoring scheduler automatically. `/api/alerts/health` reports whether it is running; manual evaluation is available through `POST /api/alerts/evaluate`.
- Demo mode uses synthetic event rows and may show fixture alerts. They are not live production capacity metrics.

The schema in [ALERT_DATABASE_SCHEMA.md](ALERT_DATABASE_SCHEMA.md) is a proposal only. Do not apply it without explicit approval and a separate migration plan.
