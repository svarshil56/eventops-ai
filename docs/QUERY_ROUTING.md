# Query Routing

Implemented deterministically in `backend/app/intelligence/query_router.py` (no LangChain/multi-agent overhead).

Before intent classification, `backend/app/orchestration/festival_knowledge.py` can answer a limited set of broad public i.FEST questions from a curated catalogue with official-source links. It does not answer detailed rules, committee/member-directory questions, or live operational questions; those continue through the routes below.

## Route Categories
- **`DATABASE`** — Registration counts, capacity utilisation, highest-registration event, comparisons, schedules, venues, and dates.
- **`DOCUMENT`** — Rules, policies, guidelines, requirements, eligibility, team size, campus entry, FAQs, leadership, committee directories, and senior/junior core rosters.
- **`COMBINED`** — Requests both live operational data and document policy; SQL and RAG run independently and are composed with source attribution.
- **`UNSUPPORTED`** — Empty, SQL-injection-like, or unmatched queries.

Roster/document questions such as “Detail on Organizing Committee, Leadership & Staff Directory,” “details about the junior core,” and “senior core” route to document RAG rather than the public catalogue. The generation prompt also instructs the model to preserve category boundaries and not merge adjacent groups. The section-aware chunker retains heading paths, but the indexed corpus must be re-ingested to apply that chunking strategy.
