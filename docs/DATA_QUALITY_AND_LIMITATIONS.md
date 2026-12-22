# i.FEST SAARTHI Data Quality and Known Limitations

## Current repository and local corpus

- The repository includes an i.FEST 2026 knowledge-base Markdown file; it is gitignored and should not be committed with the local contact roster.
- The local `RuleBook/` directory contains 25 PDFs and is gitignored. `data/documents/` currently contains no PDF rulebooks.
- The last verified Qdrant corpus contained 61 points: 48 RuleBook chunks and 13 knowledge-base chunks. These counts describe the prior local integration check, not a live guarantee; rerun `scripts/verify_qdrant.py` and retrieval checks after ingestion changes.
- The standard ingestion pipeline stores full chunk text locally. The specialized RuleBook-folder ingester also writes chunk text into Qdrant payloads; see [SECURITY_REVIEW.md](SECURITY_REVIEW.md).

## Evaluation

- `data/evaluation/questions.jsonl` contains seven illustrative schema rows, all marked `illustrative_only: true`; there are no manually verified ground-truth records.
- Retrieval and generation metrics are implemented, but no real benchmark scores are published. Demo fixtures are not valid evaluation data.

## Live operational data

- Five of six registered SQL queries are marked schema-validated. `EVENT_CAPACITY_UTILISATION` is not validated because the live event schema has no authoritative capacity source.
- The registration queries count `public.user_event_registrations` rows, not unique participants or pass purchases. The committed database/quality reports contain snapshots; recheck Neon before relying on counts.
- Alert evaluation skips events with missing capacity. Alert records are in-memory, and the monitoring scheduler is not started automatically.

For the retained historical schema/count snapshots, see [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) and [DATABASE_SCHEMA_RAW.md](DATABASE_SCHEMA_RAW.md). Re-run the documented read-only checks before relying on any snapshot.
