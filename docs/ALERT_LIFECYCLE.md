# i.FEST SAARTHI Alert Lifecycle

```text
ACTIVE  -->  ACKNOWLEDGED  -->  RESOLVED
  |                                ^
  +--------------------------------+
```

- **ACTIVE:** Condition crossed threshold; awaiting organiser review.
- **ACKNOWLEDGED:** Reviewed by an organiser; remains open so duplicates are **not** generated while still above threshold.
- **RESOLVED:** Condition dropped below `threshold - hysteresis_pct` or manually resolved. Record is **never deleted** (preserved in history).
- Re-crossing the threshold after `RESOLVED` creates a new alert record.
- With `STATE_DATABASE_URL` configured, lifecycle history is stored in the separate application-state database. Without it, local/demo mode uses process-local in-memory storage and loses history on restart.
