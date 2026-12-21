# EventOps AI — i.Fest Intelligence Studio

**EventOps AI** is a live AI event intelligence layer built on top of the **i.Fest** event-management platform and its **Neon PostgreSQL** database.

It does **not** rebuild event CRUD, registrations, or volunteer management. Instead, it provides three core capabilities from one unified interface:

1. **Document-Grounded RAG** — Hybrid retrieval (Qdrant dense vectors + BM25 with dot/space-collapsed event aliases + RRF) over all **25 i.Fest rulebooks** (`48` contextualized vectors), grounded **Gemini** answers with clean Markdown formatting, expandable source chunk excerpts, and strict abstention.
2. **Live Database Intelligence** — Parameterized, read-only SQL queries against Neon PostgreSQL for live registration counts, cross-event comparisons, and date-filtered event schedules/venues (zero PII exposed, no unrestricted LLM-generated SQL).
3. **Proactive Registration Alerts** — Deterministic capacity threshold monitoring, deduplication, and lifecycle tracking (`ACTIVE` → `ACKNOWLEDGED` → `RESOLVED`), ready once an authoritative event capacity column/source is supplied.

---

## Live Stack

| Layer | Technology | Status |
|---|---|---|
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS v4 (Midnight Plum & Rose-Copper UI) | Live (`http://localhost:3000`) |
| **Backend API** | Python 3.13, FastAPI, Pydantic Settings | Live (`http://127.0.0.1:8000`) |
| **Operational DB** | Neon PostgreSQL 18.7 (read-only, zero PII) | Connected (`27` active events, `31,192` registration mappings) |
| **Vector DB** | Qdrant Cloud (`ifest_rulebooks`, `3072` dims, `Cosine`) | Connected (`48` vectors, namespace `eventops-dev`) |
| **Embeddings & LLM** | Google Gemini (`gemini-embedding-001` + `gemini-3.5-flash-lite`) | Connected (REST via `httpx`) |
| **OCR (Scanned PDFs)** | Gemini multimodal PDF transcription (cached in `data/processed/rulebook_ocr_cache/`) | `8 / 8` image-only rulebooks transcribed |
| **Authentication** | Clerk (`@clerk/nextjs` middleware + backend `PyJWT` RS256 JWKS verification) | Enforced when `CLERK_AUTH_ENABLED=true` |
| **File Uploads** | Native HTML5 Drag & Drop + `FormData`/`XMLHttpRequest` + FastAPI `python-multipart` | Live with async background indexing |

> **Planned (ADR-011):** Adopt `langchain-qdrant` incrementally for RAG orchestration while keeping SQL intelligence strictly parameterized/read-only. See [docs/DECISIONS.md](docs/DECISIONS.md).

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
│   ├── tests/unit/             # 112 unit & integration tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/                # 6 routes + loading.tsx skeletons + Clerk sign-in/sign-up + 404
│       ├── components/         # AppShell (static sidebar), ChatGPT/Claude UI, MarkdownMessage, DropZone
│       ├── contexts/           # Async XHR UploadManagerContext
│       ├── lib/                # Env endpoints & Clerk Bearer token bridge
│       └── services/           # Typed API clients
├── RuleBook/                   # Canonical folder containing all 25 i.Fest PDF rulebooks
├── scripts/
│   ├── verify_neon.py          # Read-only Neon PostgreSQL verifier
│   ├── verify_qdrant.py        # Read-only Qdrant Cloud verifier
│   └── ingestion/
│       └── ingest_rulebook_folder.py  # pypdf + Gemini OCR + contextual Gemini embeddings -> Qdrant
├── data/                       # Local caches (chunks_store.json, OCR cache, manifests — gitignored)
├── docs/                       # Schema, metrics, data quality reports, ADRs
├── .env.example                # Clean environment template (no secrets)
└── README.md
```

---

## Setup & Running Locally

### 1. Configure Environment Variables

Copy the template and fill in your credentials (never commit `.env` or `frontend/.env.local`):

```powershell
Copy-Item .env.example .env
```

Required keys in `.env`:

- **Neon:** `DATABASE_URL` (use read-only credentials)
- **Qdrant Cloud:** `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME=ifest_rulebooks`, `QDRANT_NAMESPACE=eventops-dev`
- **Gemini:** `EMBEDDING_PROVIDER=gemini`, `GEMINI_API_KEY`, `EMBEDDING_MODEL_NAME=gemini-embedding-001`
- **Admin Key (generate locally):** `RAG_ADMIN_API_KEY`
  ```powershell
  backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
  ```
- **Clerk Auth:** `CLERK_AUTH_ENABLED=true`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES=http://localhost:3000`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`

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

The script automatically:
- Extracts selectable text with `pypdf` page-by-page.
- Runs verbatim **Gemini multimodal OCR** on scanned/image-only PDFs (cached under `data/processed/rulebook_ocr_cache/`).
- Splits text into ~350-token chunks (60-token overlap) with contextual headers (`Event`, `Document`, `Pages`).
- Embeds using `gemini-embedding-001` (`3072` dims, L2-normalized Cosine) and upserts into Qdrant Cloud + `data/processed/chunks_store.json`.

---

## Pages & Example Queries

| Route | Purpose |
|---|---|
| `/` | Command Centre overview & live subsystem readiness |
| `/chat` | ChatGPT/Claude-style AI Assistant with Markdown rendering & expandable source chunk excerpts |
| `/knowledge` | Drag-and-drop rulebook uploads & Qdrant semantic search |
| `/intelligence` | Sortable read-only SQL metrics table |
| `/alerts` | Capacity threshold alerts (active / acknowledged / resolved) |
| `/status` | Live health for API, Neon, Qdrant, Gemini AI, Clerk Auth & Monitoring Worker |

Example queries you can ask on `/chat`:
- *"Summarise the rulebook of the i.Prompt"* (works with `iprompt`, `iclash`, `ibot`, `imaze`, etc.)
- *"Which events are taking place on the 23rd Oct?"*
- *"How many people have registered for Treasure Hunt, and what are its rules?"*
- *"What are the rules for Chess64?"* (OCR-extracted)
- *"Compare registrations across all events."*

---

## Testing & Quality Checks

```powershell
# Backend lint & unit tests (112 tests)
cd backend
.\.venv\Scripts\python.exe -m ruff check . ..\scripts
.\.venv\Scripts\python.exe -m pytest

# Frontend typecheck, lint & production build
cd frontend
npm run typecheck
npm run lint
npm run build
```

---

## Key Maintenance Notes & Known Gaps

- **No `capacity` column in Neon:** `public.event` and `custom_config` JSONB do not store seat/registration capacities (only `minimumTeamSize` / `maximumTeamSize`). Live capacity-utilisation alerts remain safely idle until an external capacity source is provided.
- **Registration source of truth:** `public.event_registrations` is empty (`0` rows), which causes `v_event_registration_summary` to return `0`. All live SQL queries use `public.user_event_registrations` (`31,189 / 31,192` rows match numeric `event.event_id`; `3` orphan `'iclash'` rows documented).
- **Security:** Keep `DATABASE_URL` read-only, never expose PII, never commit `.env` / `frontend/.env.local`, and keep `CLERK_AUTH_ENABLED=true` for shared/deployed environments.

## Documentation

- [Database Schema (Live Verified)](docs/DATABASE_SCHEMA.md)
- [Registration Metrics (Live Verified)](docs/REGISTRATION_METRICS.md)
- [Data Quality Report](docs/DATA_QUALITY_REPORT.md)
- [Architectural Decisions (ADRs)](docs/DECISIONS.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [RAG Pipeline](docs/RAG_PIPELINE.md)
- [Evaluation Methodology](docs/EVALUATION.md)
