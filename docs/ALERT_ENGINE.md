# Alert Engine (Phase 6)

MVP scope: **one alert category** — `REGISTRATION_APPROACHING_CAPACITY`.

```text
Neon PostgreSQL
       |
       v
Registration Metrics (SQLIntelligenceTools)
       |
       v
Capacity Calculation (registration_count / capacity * 100)
       |
       v
Threshold Evaluation (REGISTRATION_WARNING_THRESHOLD=85)
       |
       v
Deduplication (alert_type::event_id)
       |
       v
Alert Persistence (EventOps AI-owned repository)
       |
       v
Organiser Dashboard (/alerts)
```

## Safeguards
- Reuses `SQLIntelligenceTools.get_capacity_utilisation()`; never duplicates SQL logic.
- Handles `NULL`, zero, negative, boolean, or non-numeric capacity/count safely (skips event, never raises division-by-zero).
- Uses configurable hysteresis (`ALERT_HYSTERESIS_PCT=2.0`) to prevent flapping around the threshold.
