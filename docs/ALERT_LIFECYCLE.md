# Alert Lifecycle

```text
ACTIVE  -->  ACKNOWLEDGED  -->  RESOLVED
  |                                ^
  +--------------------------------+
```

- **ACTIVE:** Condition crossed threshold; awaiting organiser review.
- **ACKNOWLEDGED:** Reviewed by an organiser; remains open so duplicates are **not** generated while still above threshold.
- **RESOLVED:** Condition dropped below `threshold - hysteresis_pct` or manually resolved. Record is **never deleted** (preserved in history).
- Re-crossing the threshold after `RESOLVED` creates a new alert record.
- Lifecycle history is retained only in the current process's `InMemoryAlertRepository`; it is lost on backend restart. The proposed Neon schema is not applied.
