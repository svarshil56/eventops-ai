# End-to-End Flows

1. **Policy (`DOCUMENT_QUERY`):** Executes Hybrid RAG → LLM → citation validation → abstention. Does **not** touch SQL.
2. **Live Metric (`DATABASE_QUERY`):** Executes allowlisted read-only SQL → timestamped metrics. Does **not** touch RAG.
3. **Combined (`COMBINED_QUERY`):** Executes both independently and composes clearly attributed sections. Partial failures return the surviving source with `status="partial"`.
4. **Alerts (`ALERT_QUERY`):** Returns active records from the process-local alert repository. The live schema has no capacity source, so live evaluation skips events with missing capacity; demo mode may return synthetic fixture alerts.
5. **Unsupported (`UNSUPPORTED_QUERY`):** Returns a clear scope message without executing any subsystem.
