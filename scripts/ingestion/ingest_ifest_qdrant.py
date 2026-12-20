"""Ingest downloaded i.Fest rulebook PDFs into live Qdrant Cloud using Gemini embeddings.

Automatically attaches event_id and event_name from `<event_id>_<slug>.pdf` filenames.
Skips image-only PDFs with zero selectable text (OCR pending) and reports counts honestly.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.rag.service import build_ingestion_pipeline  # noqa: E402

FILENAME_RE = re.compile(r"^(\d+)_(.+)\.pdf$", re.IGNORECASE)

PRETTY_NAMES: dict[str, str] = {
    "1": "i.Prompt",
    "2": "i.Clash",
    "4": "AI Triathlon",
    "5": "BlindC",
    "7": "i.Quiz",
    "9": "Catch The Flag",
    "11": "FizzBuzz",
    "12": "i.Papyrus",
    "14": "Reverse Coding",
    "16": "Chess64",
    "17": "i.OHunt",
    "19": "i.Ganith",
    "21": "i.Relay",
    "23": "Robo Soccer",
    "26": "Treasure Hunt",
    "27": "CryptoTrade",
    "28": "CineCraft",
    "29": "i.Capture",
    "30": "RepoReboot",
    "43": "LineFollower",
}


def main() -> None:
    settings = get_settings()
    rulebooks_dir = ROOT / "data" / "documents" / "rulebooks"
    pdfs = sorted(rulebooks_dir.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {rulebooks_dir}")
        sys.exit(1)

    pipeline = build_ingestion_pipeline(settings)
    summary = {
        "collection": settings.qdrant_collection_name,
        "namespace": settings.active_vector_namespace,
        "embedding_model": settings.embedding_model_name,
        "ingested": 0,
        "skipped": 0,
        "failed": 0,
        "total_chunks": 0,
        "total_vectors": 0,
        "details": [],
    }

    for pdf in pdfs:
        m = FILENAME_RE.match(pdf.name)
        ev_id = str(int(m.group(1))) if m else None
        ev_name = PRETTY_NAMES.get(ev_id or "", m.group(2).replace("_", " ").title() if m else None)

        report = pipeline.ingest_file(
            pdf,
            input_root=rulebooks_dir,
            event_id=ev_id,
            event_name=ev_name,
            force=False,
        )
        res = report.results[0]
        if res.status == "ingested":
            summary["ingested"] += 1
        elif res.status == "skipped":
            summary["skipped"] += 1
        else:
            summary["failed"] += 1
        summary["total_chunks"] += report.chunks_generated
        summary["total_vectors"] += report.vectors_upserted
        summary["details"].append(
            {
                "file": pdf.name,
                "event_id": ev_id,
                "event_name": ev_name,
                "status": res.status,
                "chunks": res.chunk_count,
                "error": res.error,
            }
        )
        print(
            f"[{res.status.upper():<8}] {pdf.name:<24} event={ev_name:<16} "
            f"chunks={res.chunk_count}"
            + (f" err={res.error}" if res.error else "")
        )

    print("\n--- SUMMARY ---")
    print(json.dumps({k: v for k, v in summary.items() if k != "details"}, indent=2))


if __name__ == "__main__":
    main()
