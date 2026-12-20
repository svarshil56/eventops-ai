# Data Quality & Limitations

- **Source Documents:** `data/documents/` currently contains **0** real event PDFs/FAQs. No synthetic policies are treated as real ground truth.
- **Evaluation Dataset:** `data/evaluation/questions.jsonl` contains **7** `illustrative_only: true` schema rows; **0** verified Q&A records exist yet.
- **Database Schema:** All SQL templates in `scripts/database/` and `backend/app/intelligence/query_registry.py` carry `schema_validated = False`. Historical table notes (`users`, `pass_purchases`, `user_event_registrations`, `event_registrations`, `team`) have **not** been re-verified against live Neon PostgreSQL.
- **Business Metric Ambiguities:** Confirm confirmed-registration status filters, pass purchases vs. event registrations, team vs. individual counting, timezone handling, and missing/zero capacities once live Neon credentials are available.
