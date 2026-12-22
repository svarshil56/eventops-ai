# i.FEST SAARTHI

*Your i.FEST Companion*

> Namaste! Main aapka i.FEST SAARTHI hoon. Events, schedules, registrations ya festival se judi kisi bhi jaankari ke liye mujhse poochhein!

**i.FEST SAARTHI** is the AI event-intelligence layer for the official **i.FEST** event-management platform and its **Neon PostgreSQL** database.

It does **not** rebuild event CRUD, registrations, or volunteer management. Instead, it provides four capabilities through its assistant and supporting APIs:

1. **Document-Grounded RAG** — Hybrid retrieval (Qdrant dense vectors + BM25 + RRF) for detailed rules and organizer/core-member directory questions, with grounded Gemini answers, citations, and abstention. The shared ingestion pipeline now uses section-aware chunking; the prior local corpus snapshot was 25 i.FEST rulebooks (48 chunks) plus 13 knowledge-base chunks (61 vectors total), before re-ingestion with the current chunker.
2. **Curated Public Festival Information** — A small deterministic, source-linked catalogue handles supported broad questions about i.FEST dates, theme, venue, organizer, registration links, and competition topics. Detailed policies, committee/member directories, and live metrics still use document or database routes.
3. **Live Database Intelligence** — Parameterized, read-only SQL queries against Neon PostgreSQL for live registration counts, cross-event comparisons, and date-filtered event schedules/venues (zero PII exposed, no unrestricted LLM-generated SQL).
4. **Capacity Alert Foundation** — Deterministic threshold rules, deduplication, and lifecycle code exist, but the live database has no authoritative capacity source. Alert state is persisted in the separate application database when configured; the production worker runs outside the API process. Real capacity alerts remain unavailable until an authoritative capacity source is provided.

---

## Live Stack

| Layer | Technology | Status |
|---|---|---|
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS v4 | Runs locally at `http://localhost:3000` |
| **Backend API** | Python, FastAPI, Pydantic Settings | Runs locally at `http://127.0.0.1:8000` |
| **Operational DB** | Neon PostgreSQL (read-only queries) | Schema/count snapshot last recorded 27 active events and 31,192 registration mappings; re-verify before operational use |
| **Vector DB** | Qdrant Cloud (`ifest_rulebooks`, 3072 dims, Cosine) | Last verified snapshot: 61 points (48 RuleBook + 13 knowledge-base chunks), namespace `eventops-dev` |
| **Embeddings & LLM** | Google Gemini (`gemini-embedding-001` + `gemini-3.5-flash-lite`) | Configured provider; use the integration checks below to confirm current connectivity |
| **OCR (Scanned PDFs)** | Gemini multimodal PDF transcription, cached locally | Prior RuleBook ingestion reported 8 image-only PDFs transcribed |
| **Authentication** | Clerk frontend middleware + backend RS256 JWT verification | Optional; enforce by configuring Clerk on both sides. Disabled by default for local development |
| **File Uploads** | Authenticated upload API, background tasks, and retained drag-and-drop UI | Backend capability exists; `/knowledge` currently redirects to `/`, so upload UI is not exposed. Jobs are process-local and do not survive backend restarts |

> **Frontend route visibility:** `/` is the public i.FEST landing/dashboard and `/chat` is the assistant workspace. `/overview` redirects to `/`; `/knowledge`, `/intelligence`, `/alerts`, and `/status` are redirected to `/` by middleware, even though their page components and backend APIs remain in the repository. **Not in the current runtime:** LangChain adoption remains a future proposal (ADR-011); the existing hand-built RAG pipeline is active. Integration counts are snapshots, not live health checks. See [docs/INTEGRATION_STATUS.md](docs/INTEGRATION_STATUS.md).

---

## Repository Structure

```text
eventops-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes/         # FastAPI endpoints (assistant, intelligence, rag, uploads, alerts, health)
│   │   ├── alerts/             # Capacity alert engine, deduplication, lifecycle & scheduler
│   │   ├── core/               # Config, Clerk RS256 JWT auth, logging, retry, exceptions
│   │   ├── database/           # Read-only Neon PostgreSQL executor & safety guards
│   │   ├── intelligence/       # Allowlisted SQL registry, query router, validators, tools
│   │   ├── orchestration/      # Unified intent classifier, execution plan, response composer
│   │   └── rag/                # Chunking, Gemini embedder/LLM, Qdrant store, BM25/RRF, citations
│   ├── tests/                  # Backend unit and integration tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/                # Landing, chat, legacy internal routes, Clerk sign-in/sign-up, 404
│       ├── components/         # Festival dashboard, chat/citation UI, and retained internal-page components
│       ├── contexts/           # Async XHR UploadManagerContext
│       ├── lib/                # Env endpoints & Clerk Bearer token bridge
│       └── services/           # Typed API clients
├── RuleBook/                   # Local-only, gitignored folder with 25 i.FEST PDF rulebooks
├── IFEST_2026_RAG_KNOWLEDGE_BASE.md  # Local-only, gitignored knowledge base
├── scripts/
│   ├── verify_neon.py          # Read-only Neon PostgreSQL verifier
│   ├── verify_qdrant.py        # Read-only Qdrant Cloud verifier
│   └── ingestion/
│       └── ingest_rulebook_folder.py  # pypdf + Gemini OCR + contextual Gemini embeddings -> Qdrant
├── data/                       # Local caches (chunks_store.json, OCR cache, manifests — gitignored)
├── docs/                       # Schema, metrics, data quality reports, ADRs
├── .env.example                # Environment template (no secrets)
└── README.md
```

---

## Setup & Running Locally

### 1. Configure Environment Variables

For live integrations, copy the template and configure the required providers (never commit `.env` or `frontend/.env.local`). Local demo mode does not require live credentials:

```powershell
Copy-Item .env.example .env
```

For live mode, configure the relevant keys in `.env`:

- **Neon:** `DATABASE_URL` (use read-only credentials)
- **Qdrant Cloud:** `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME=ifest_rulebooks`, `QDRANT_NAMESPACE=eventops-dev`
- **Gemini:** `EMBEDDING_PROVIDER=gemini`, `GEMINI_API_KEY`, `EMBEDDING_MODEL_NAME=gemini-embedding-001`
- **Admin Key (generate locally):** `RAG_ADMIN_API_KEY`
  ```powershell
  backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
  ```
- **Clerk Auth:** `CLERK_AUTH_ENABLED=true`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES=http://localhost:3000`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`

For current settings and deployment instructions, see [Credential Onboarding](docs/CREDENTIAL_ONBOARDING.md), [Production Operations](docs/PRODUCTION_OPERATIONS.md), and [Vercel frontend / Render backend deployment](docs/VERCEL_RENDER_DEPLOYMENT.md).

Sync the public & Clerk keys to `frontend/.env.local`:

```powershell
backend\.venv\Scripts\python.exe -c "from pathlib import Path; src=Path('.env').read_text().splitlines(); keep=[l.strip() for l in src if l.strip() and not l.startswith('#') and l.strip().startswith(('NEXT_PUBLIC_','CLERK_SECRET_KEY='))]; keep.append('NEXT_PUBLIC_DEMO_MODE=false'); Path('frontend/.env.local').write_text('\n'.join(keep)+'\n')"
```

### 2. Start the Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DEMO_MODE="false"
$env:APP_ENV="development"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Health check: http://127.0.0.1:8000/health
- Interactive OpenAPI docs: http://127.0.0.1:8000/docs

### 3. Start the Frontend (Next.js)

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

- Open: http://localhost:3000

### 4. Verify Live Connections (Read-Only)

```powershell
backend\.venv\Scripts\python.exe scripts\verify_neon.py
backend\.venv\Scripts\python.exe scripts\verify_qdrant.py
```

### 5. Re-Ingest Rulebooks (`RuleBook/` → Qdrant)

Whenever PDFs in `RuleBook/` are added or updated:

```powershell
backend\.venv\Scripts\python.exe -u scripts\ingestion\ingest_rulebook_folder.py
```

**Important:** This utility clears and rebuilds `data/processed/chunks_store.json` before indexing RuleBook PDFs, but does not delete old Qdrant points. It can remove local text needed to hydrate other indexed documents, including the knowledge base; review [RAG_PIPELINE.md](docs/RAG_PIPELINE.md) before running it and restore/re-ingest any other corpus deliberately.

The root `IFEST_2026_RAG_KNOWLEDGE_BASE.md` is local-only and gitignored. It was indexed through the shared pipeline; there is no knowledge-base-specific ingestion script, but the generic `python -m app.rag.ingestion.cli --file ...` can ingest it. The API path is outside the default `RAG_ALLOWED_INGEST_ROOT`; use only an approved ingestion path/configuration. Re-ingest after the section-aware chunker change and review the manifest before pruning old vector IDs.

The script automatically:
- Extracts selectable text with `pypdf` page-by-page.
- Runs verbatim **Gemini multimodal OCR** on scanned/image-only PDFs (cached under `data/processed/rulebook_ocr_cache/`).
- Splits text into ~350-token chunks (60-token overlap) with contextual headers (`Event`, `Document`, `Pages`).
- Embeds using `gemini-embedding-001` (`3072` dims, L2-normalized Cosine) and upserts into Qdrant Cloud + `data/processed/chunks_store.json`.

---

## Pages & Example Queries

| Route | Purpose |
|---|---|
| `/` | Public i.FEST landing page and festival dashboard |
| `/chat` | SAARTHI assistant with cited document answers and supported live database queries |
| `/overview` | Redirects to `/` |
| `/knowledge`, `/intelligence`, `/alerts`, `/status` | Redirect to `/`; page components and their backend APIs remain in source but are not exposed through these frontend routes |

Example queries you can ask on `/chat`:
- *"Summarise the rulebook of the i.Prompt"* (works with `iprompt`, `iclash`, `ibot`, `imaze`, etc.)
- *"Which events are taking place on the 23rd Oct?"*
- *"How many people have registered for Treasure Hunt, and what are its rules?"*
- *"What are the rules for Chess64?"* (OCR-extracted)
- *"Summarise the list of all the junior core members."* (document RAG; re-index the local corpus with the current section-aware chunker)
- *"Compare registrations across all events."*

---

## Testing & Quality Checks

```powershell
# Backend lint & tests
Push-Location backend
.\.venv\Scripts\python.exe -m ruff check . ..\scripts
.\.venv\Scripts\python.exe -m pytest
Pop-Location

# Frontend typecheck, lint & production build
Push-Location frontend
npm run typecheck
npm run lint
npm run build
Pop-Location
```

---

## Key Maintenance Notes & Known Gaps

- **No `capacity` column in Neon:** `public.event` and `custom_config` JSONB do not store seat/registration capacities (only `minimumTeamSize` / `maximumTeamSize`). Live capacity-utilisation alerts remain safely idle until an external capacity source is provided.
- **Alert persistence/scheduling:** Alert records are in-memory and lost on restart; the monitoring scheduler implementation is not started automatically by the app.
- **Registration source of truth:** `public.event_registrations` is empty (`0` rows), which causes `v_event_registration_summary` to return `0`. All live SQL queries use `public.user_event_registrations` (`31,189 / 31,192` rows match numeric `event.event_id`; `3` orphan `'iclash'` rows documented).
- **Security:** Keep `DATABASE_URL` read-only, do not expose participant PII, protect Qdrant and local document stores (the knowledge base includes organizer/member contact details), never commit `.env` / `frontend/.env.local`, and enable Clerk for shared/deployed environments.
- **Snapshot counts:** Database and Qdrant figures above are last-verified snapshots, not live status. Re-run the checks before making operational decisions.

## Documentation

- [Database Schema Snapshot](docs/DATABASE_SCHEMA.md)
- [Registration Metrics Snapshot](docs/REGISTRATION_METRICS.md)
- [Data Quality and Known Limitations](docs/DATA_QUALITY_AND_LIMITATIONS.md)
- [Architectural Decisions (ADRs)](docs/DECISIONS.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [RAG Pipeline](docs/RAG_PIPELINE.md)
- [Section-Aware Reindexing](docs/RAG_SECTION_REINDEX.md)
- [Query Routing](docs/QUERY_ROUTING.md)
- [API Contract](docs/API_CONTRACT.md)
- [Frontend Routes](docs/FRONTEND_ARCHITECTURE.md)
- [Integration Status](docs/INTEGRATION_STATUS.md)
- [Testing Strategy](docs/TESTING_STRATEGY.md)
- [Evaluation Methodology](docs/EVALUATION.md)
- [Documentation Index](docs/README.md)
