# Data Quality Report (Historical Live Neon and Document Snapshot)

> **Historical snapshot:** The database observations and `data/documents/rulebooks/` inventory below are retained as an audit record. They are not a current integration-status page. The live stack has since moved to Qdrant/Gemini, and the local corpus now includes a separate ignored `RuleBook/` directory; see [DATA_QUALITY_AND_LIMITATIONS.md](DATA_QUALITY_AND_LIMITATIONS.md) and [INTEGRATION_STATUS.md](INTEGRATION_STATUS.md) for current implementation notes.

This report tracks verified observations only from read-only Neon PostgreSQL 18.7 queries
and the 20 publicly accessible Google Drive rulebook PDFs downloaded into `data/documents/rulebooks/`.
No participant PII was accessed or recorded.

## 1. Integration Readiness Status

| Integration / Asset | Status | Notes |
|---|---|---|
| Neon PostgreSQL (read-only) | **OPERATIONAL** | PostgreSQL 18.7, 34 public tables/views verified |
| Schema inspection tooling | **Verified** | [DATABASE_SCHEMA_RAW.md](DATABASE_SCHEMA_RAW.md) generated |
| SQL query registry | **Partially Validated** | 5/6 queries validated (`EVENT_CAPACITY_UTILISATION` blocked: no capacity column) |
| Event rulebook PDFs (`data/documents/rulebooks/`) | **20 / 21 links downloaded** | 20 direct PDFs downloaded (`failed=0`), 1 Drive folder link (`i.Ride`), 6 active events have `NULL` rulebook URL |
| Document text extraction (`data/processed/`) | **14 / 20 text extracted** | 14 PDFs extracted cleanly; **6 PDFs are image-only (`empty_text`)** requiring OCR |
| Pinecone Vector DB | Historical / superseded | Qdrant is now the primary vector store; Pinecone remains optional legacy |
| LLM / Embeddings | Historical / superseded | Gemini is now the configured embedding and answer-generation provider |

## 2. Database Observations (Verified Live)

### Critical Structural Findings
- **No `capacity` field exists:** Neither `public.event` nor `public.event.custom_config` JSONB stores event capacity/seat limits (only `isFunEvent`, `isRoboEvent`, `isTeamEvent`, `isTechnicalEvent`, `minimumTeamSize`, `maximumTeamSize`). Live capacity-utilisation alerts cannot fire until an authoritative capacity source is supplied.
- **Empty `public.event_registrations` & zeroed view:** `public.event_registrations` has `0` rows. As a result, `public.v_event_registration_summary` returns `0` for **all 38 events**.
- **Active registrations live in `public.user_event_registrations`:** `31,192` rows across `2,618` distinct emails (`event_id` is `varchar` with **no FK constraint**). `31,189` rows match numeric `public.event.event_id`; **3 orphan rows** have `event_id = 'iclash'` (should map to `event_id = 2`, `i.Clash`).
- **Empty team tables:** `public.team` (`0`) and `public.team_members` (`0`).

### Row-Level Data Quality Issues
- **Duplicate event names (active vs. soft-deleted/closed):**
  - `i.Maze`: `event_id = 42` (open=false, deleted=false, 16 regs) & `event_id = 44` (open=true, deleted=false, 3 regs)
  - `FizzBuzz`: `event_id = 6` (deleted=true) & `event_id = 11` (active, 1,355 regs)
  - `i.Ride`: `event_id = 18` (deleted=true) & `event_id = 31` (active, 1,514 regs)
  - `CarbonQuest – The Net-Zero Challenge`: `event_id = 46` (deleted=true, **90 regs!**) & `event_id = 48` (active, 589 regs)
  - `SolarSprint – Solar Innovation Challenge`: `event_id = 47` (deleted=true, **87 regs!**) & `event_id = 49` (active, 598 regs)
- **Trailing whitespace in `event_name`:** `"AI Triathlon "`, `"FizzBuzz "`, `"LineFollower "`. (Queries now apply `TRIM()`.)
- **Inverted / anomalous timestamps:**
  - `I.Bot` (`24`): `event_start_at = 2026-10-23 17:00+00`, `event_end_at = 2026-10-22 18:30+00` (end before start).
  - `CineCraft` (`28`): `event_start_at = 2026-10-21 03:30+00`, `event_end_at = 2026-10-20 18:30+00` (end before start).
  - `Reverse Coding` (`14`): `event_end_at = 2026-11-25` (1 month after start).
  - `i.Maze` (`44`): `event_start_at = 2026-09-24` (1 month before `event_date`).
  - `i.Quiz` (`7`): `event_date = 2026-10-25`, `event_start_at = 2026-10-24`.
- **Nullable category:** `Open Box` (`45`) has `category_id = NULL`.

## 3. Document Observations (27 Active Events)

- **Direct Google Drive PDFs downloaded:** **20** (`failed=0`, saved in `data/documents/rulebooks/`).
- **Successfully extracted selectable text:** **14** PDFs (41 pages total).
- **Image-only / flattened PDFs requiring OCR (`empty_text`):** **6** PDFs (14 pages total, ~4.7 MB each):
  - `02_i_clash.pdf` (3 pages)
  - `11_fizzbuzz.pdf` (2 pages)
  - `14_reverse_coding.pdf` (2 pages)
  - `16_chess64.pdf` (2 pages)
  - `17_i_ohunt.pdf` (2 pages)
  - `21_i_relay.pdf` (3 pages)
- **Master Google Drive folder containing all event rulebooks:**
  - https://drive.google.com/drive/folders/1X-AlqJg0TOU1gHhKVyNGlKLJDm_xJBWS
  - *(Also linked directly on `i.Ride`, `event_id = 31` — can be used to source missing rulebooks for `I.Bot`, `i.Maze`, `Open Box`, `CarbonQuest`, and `SolarSprint`.)*
- **Active events with `NULL` rulebook URL:** **6**
  - `I.Bot` (`24`), `i.Maze` (`42`), `i.Maze` (`44`), `Open Box` (`45`), `CarbonQuest` (`48`), `SolarSprint` (`49`).
- **Event metadata linkage note:** `extract_documents.py` wrote `event_id: null` in `manifest.json`; the next ingestion step should attach `event_id` and `event_name` from the filename prefix (`<event_id>_<slug>.pdf`) and Neon lookup before Pinecone upsert.

## 4. Historical Action Items (at time of this snapshot)

1. Supply authoritative event capacities (spreadsheet/JSON/table) to enable live capacity-utilisation alerts.
2. Run OCR on the 6 image-only rulebook PDFs (`02_i_clash`, `11_fizzbuzz`, `14_reverse_coding`, `16_chess64`, `17_i_ohunt`, `21_i_relay`).
3. Manually inspect/download the `i.Ride` Google Drive folder and source rulebooks for the 6 events missing URLs.
4. Decide whether to map the 3 `'iclash'` orphan rows to `event_id = 2` (`i.Clash`) and how to handle the 177 registrations still attached to soft-deleted `CarbonQuest` (`46`) and `SolarSprint` (`47`).
5. Historical action item: Pinecone setup was superseded by Qdrant ingestion. Use the Qdrant workflows in [RAG_PIPELINE.md](RAG_PIPELINE.md) for any current re-ingestion.
