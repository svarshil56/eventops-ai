# Query Routing (Phase 5)

Implemented deterministically in `backend/app/intelligence/query_router.py` (no LangChain/multi-agent overhead).

## Route Categories
- **`DATABASE`** — Registration counts, capacity utilisation, highest event, comparisons, schedules, venues.
- **`DOCUMENT`** — Rules, policies, guidelines, requirements, eligibility, team size, campus entry, delays, refunds, FAQs.
- **`COMBINED`** — Requests both live operational data and document policy (runs SQL + RAG independently and merges cleanly via `ResponseBuilder`).
- **`UNSUPPORTED`** — Empty, ambiguous, or SQL-injection-like inputs.
