# i.FEST SAARTHI Capacity Alert Engine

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
Application-state repository
```

## Current behavior and limits

- The event schema has no authoritative capacity field. The registered capacity query returns `NULL` for capacity and utilisation, and the engine skips those rows; live database evaluation therefore cannot create real capacity alerts.
- When `STATE_DATABASE_URL` is configured, alert records are stored in the separate application-state database in `saarthi_state`; local/demo mode can use the process-local in-memory repository.
- Production monitoring runs in the separate worker (`python -m app.worker`), not in API startup. Manual evaluation is available through `POST /api/alerts/evaluate`.
- Demo mode uses synthetic event rows and may show fixture alerts. They are not live production capacity metrics.
