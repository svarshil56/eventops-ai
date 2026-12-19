# Error Handling & Partial Failures

- Every request carries an `X-Request-ID` logged across backend subsystems.
- Exceptions in one subsystem (SQL, RAG, Alerts) are isolated inside `EventOpsOrchestrator.handle_query()`.
- Combined queries return `status="partial"` with explicit `warnings[]` when one source fails and the other succeeds.
- Unhandled exceptions return sanitized generic payloads with no stack traces, raw SQL, or credentials.
- No secrets, participant PII, or full sensitive document contents are logged.
