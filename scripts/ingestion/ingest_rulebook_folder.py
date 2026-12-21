"""Clean, high-accuracy ingestion of ALL PDFs from the local `RuleBook/` directory into Qdrant.

Features:
- Strictly uses `RuleBook/` only (no legacy `data/documents/rulebooks/` files).
- Extracts selectable text with `pypdf` page-by-page.
- Uses Gemini multimodal PDF transcription (`gemini-3.5-flash-lite`) for image-only/flattened
  PDFs with <50 extracted characters, preserving page boundaries verbatim.
- Contextual-header chunking (~350 tokens, 60-token overlap) so dense embeddings strongly bind
  every rule chunk to its exact i.Fest event name and document.
- Embeds with `gemini-embedding-001` (3072 dims, L2-normalized Cosine, RETRIEVAL_DOCUMENT)
  and upserts into Qdrant Cloud (`ifest_rulebooks`).
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.rag.chunking.fixed_chunker import FixedSizeChunker  # noqa: E402
from app.rag.embeddings.gemini_embedder import GeminiEmbedder  # noqa: E402
from app.rag.ingestion.cleaner import clean_text  # noqa: E402
from app.rag.models import DocumentRecord, ExtractedPage  # noqa: E402
from app.rag.vector_store.chunk_store import LocalChunkStore  # noqa: E402
from app.rag.vector_store.qdrant_store import QdrantVectorStore  # noqa: E402

RULEBOOK_DIR = ROOT / "RuleBook"
CACHE_DIR = ROOT / "data" / "processed" / "rulebook_ocr_cache"

# Verified against live Neon PostgreSQL `public.event` (event_id, canonical event_name)
EVENT_MAP: dict[str, tuple[str | None, str]] = {
    "AI_Triathlon_Rulebook_26.pdf": ("4", "AI Triathlon"),
    "BlindC_Rulebook_26.pdf": ("5", "BlindC"),
    "CarbonQuest Rule Book.pdf": ("48", "CarbonQuest – The Net-Zero Challenge"),
    "CatchTheFlag_Rulebook_26.pdf": ("9", "Catch The Flag"),
    "Chess64_Rulebook_26.pdf": ("16", "Chess64"),
    "Cinecraft_Rulebook_26.pdf": ("28", "CineCraft"),
    "CryptoTrade_Rulebook_26.pdf": ("27", "CryptoTrade"),
    "FizzBuzz_Rulebook_26.pdf": ("11", "FizzBuzz"),
    "i.Bot_Rulebook_26.pdf": ("24", "I.Bot"),
    "i.Capture_Rulebook_26.pdf": ("29", "i.Capture"),
    "i.Clash_Rulebook_26.pdf": ("2", "i.Clash"),
    "i.Ganith_RuleBook_26.pdf": ("19", "i.Ganith"),
    "i.Maze_Rulebook_26.pdf": ("44", "i.Maze"),
    "i.Ohunt_Rulebook_26.pdf": ("17", "i.OHunt"),
    "i.Papyrus_Rulebook_26.pdf": ("12", "i.Papyrus"),
    "i.Prompt_Rulebook_26.pdf": ("1", "i.Prompt"),
    "i.Quiz_Rulebook_26.pdf": ("7", "i.Quiz"),
    "i.Relay_Rulebook_26.pdf": ("21", "i.Relay"),
    "i.Ride_Rulebook_26.pdf": ("31", "i.Ride"),
    "LineFollower_Rulebook_26.pdf": ("43", "LineFollower"),
    "RepoReboot_Rulebook_26.pdf": ("30", "RepoReboot"),
    "ReverseCoding_Rulebook_26.pdf": ("14", "Reverse Coding"),
    "RoboSoccer_Rulebook_26.pdf": ("23", "Robo Soccer"),
    "Solar_Sprint_Rulebook.pdf": ("49", "SolarSprint – Solar Innovation Challenge"),
    "Treasure_Hunt_Rulebook_26.pdf": ("26", "Treasure Hunt"),
}


def _slug_doc_id(filename: str, content_hash: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", "-", Path(filename).stem.lower()).strip("-")
    return f"{stem}-{content_hash[:12]}"


def _extract_with_pypdf(pdf_path: Path) -> tuple[list[ExtractedPage], int]:
    reader = PdfReader(str(pdf_path))
    pages: list[ExtractedPage] = []
    total_chars = 0
    for idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        cleaned = clean_text(raw)
        total_chars += len(cleaned)
        pages.append(ExtractedPage(page_number=idx, text=cleaned))
    return pages, total_chars


def _extract_with_gemini_ocr(
    pdf_path: Path, api_key: str, model_name: str, expected_pages: int
) -> list[ExtractedPage]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"{pdf_path.stem}.json"
    if cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        return [ExtractedPage(page_number=int(p["page_number"]), text=p["text"]) for p in cached]

    b64_pdf = base64.b64encode(pdf_path.read_bytes()).decode("ascii")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    prompt = (
        "Transcribe ALL text visible in this PDF rulebook verbatim, page by page. "
        "Preserve headings, bullet points, numbers, dates, fees, team sizes, rules, "
        "scoring, disqualification criteria, and coordinator contacts exactly as written. "
        "Do NOT summarize, do NOT omit any rule, and do NOT invent anything. "
        'Return ONLY valid JSON: {"pages": [{"page_number": 1, "text": "..."}]}'
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"inline_data": {"mime_type": "application/pdf", "data": b64_pdf}},
                    {"text": prompt},
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            with httpx.Client(timeout=90.0) as client:
                resp = client.post(url, params={"key": api_key}, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = "".join(
                p.get("text", "")
                for p in data["candidates"][0]["content"]["parts"]
                if isinstance(p, dict)
            ).strip()
            parsed = json.loads(text)
            raw_pages = parsed.get("pages", [])
            pages: list[ExtractedPage] = []
            for idx, item in enumerate(raw_pages, start=1):
                pnum = int(item.get("page_number", idx))
                ptext = clean_text(str(item.get("text", "")))
                if ptext:
                    pages.append(ExtractedPage(page_number=pnum, text=ptext))
            if not pages:
                raise ValueError(f"Gemini OCR returned empty pages (expected ~{expected_pages})")
            cache_file.write_text(
                json.dumps(
                    [{"page_number": p.page_number, "text": p.text} for p in pages],
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            return pages
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * attempt)

    raise RuntimeError(f"Gemini OCR failed for {pdf_path.name}: {last_err}")


def main() -> None:
    settings = get_settings()
    if not RULEBOOK_DIR.exists():
        raise SystemExit(f"Missing directory: {RULEBOOK_DIR}")

    gemini_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    if not gemini_key:
        raise SystemExit("GEMINI_API_KEY is required in .env")

    ocr_model = (
        settings.llm_model_name
        if settings.llm_model_name and "mistral" not in settings.llm_model_name.lower()
        else "gemini-3.5-flash-lite"
    )

    embedder = GeminiEmbedder(
        api_key=gemini_key,
        model_name=settings.embedding_model_name,
        expected_dimension=settings.embedding_dimension,
        normalize_embeddings=True,
    )
    vector_store = QdrantVectorStore(
        url=settings.qdrant_url or "",
        collection_name=settings.qdrant_collection_name,
        api_key=settings.qdrant_api_key.get_secret_value() if settings.qdrant_api_key else None,
        expected_dimension=settings.embedding_dimension,
    )
    chunk_store = LocalChunkStore(ROOT / "data" / "processed" / "chunks_store.json")
    # Fresh chunk store strictly for RuleBook/
    chunk_store_path = ROOT / "data" / "processed" / "chunks_store.json"
    if chunk_store_path.exists():
        chunk_store_path.unlink()
    chunk_store = LocalChunkStore(chunk_store_path)

    chunker = FixedSizeChunker(chunk_size_tokens=350, overlap_tokens=60)
    pdfs = sorted(RULEBOOK_DIR.glob("*.pdf"))
    print(f"Found {len(pdfs)} PDF(s) in {RULEBOOK_DIR}\n")

    all_chunks_to_store = []
    manifest_docs: dict[str, Any] = {}
    meta_entries: list[dict[str, Any]] = []
    total_vectors = 0
    ocr_count = 0
    text_count = 0

    for pdf in pdfs:
        raw_bytes = pdf.read_bytes()
        content_hash = hashlib.sha256(raw_bytes).hexdigest()
        doc_id = _slug_doc_id(pdf.name, content_hash)
        ev_id, ev_name = EVENT_MAP.get(pdf.name, (None, pdf.stem))

        pages, char_count = _extract_with_pypdf(pdf)
        method = "pypdf"
        if char_count < 50:
            method = "gemini_ocr"
            ocr_count += 1
            print(f"[OCR   ] {pdf.name:<32} -> transcribing {len(pages)} pages via {ocr_model}...")
            pages = _extract_with_gemini_ocr(pdf, gemini_key, ocr_model, len(pages))
        else:
            text_count += 1

        loaded_doc = DocumentRecord(
            document_id=doc_id,
            document_name=pdf.name,
            source_reference=f"RuleBook/{pdf.name}",
            document_type="rulebook",
            content_hash=content_hash,
            pages=pages,
            event_id=ev_id,
            event_name=ev_name,
        )
        chunks = chunker.chunk_document(loaded_doc)
        if not chunks:
            print(f"[EMPTY ] {pdf.name:<32} ({method}) -> 0 chunks")
            continue

        # Contextualized text strictly for embedding quality (binds event name to every chunk)
        embed_texts = [
            f"Event: {ev_name}\nDocument: {pdf.name}\nType: i.Fest Event Rulebook\n"
            f"Pages: {c.page_number}-{c.page_end}\n\n{c.text}"
            for c in chunks
        ]
        vectors = embedder.embed_documents(embed_texts, batch_size=16)

        upsert_payload = []
        for chunk, vec in zip(chunks, vectors, strict=True):
            metadata = {
                "document_id": chunk.document_id,
                "document_name": chunk.document_name,
                "document_type": chunk.document_type,
                "event_id": chunk.event_id,
                "event_name": chunk.event_name,
                "page_number": chunk.page_number,
                "page_end": chunk.page_end,
                "chunk_index": chunk.chunk_index,
                "source_reference": chunk.source_reference,
                "extraction_method": method,
                "text": chunk.text,
            }
            upsert_payload.append((chunk.chunk_id, vec, metadata))

        upserted = vector_store.upsert(upsert_payload, namespace=settings.active_vector_namespace)
        total_vectors += upserted
        all_chunks_to_store.extend(chunks)

        now_iso = datetime.now(UTC).isoformat()
        manifest_docs[loaded_doc.source_reference] = {
            "document_id": doc_id,
            "document_name": pdf.name,
            "content_hash": content_hash,
            "last_processed_at": now_iso,
            "ingestion_status": "completed",
            "chunk_count": len(chunks),
            "chunk_ids": [c.chunk_id for c in chunks],
            "embedding_model": settings.embedding_model_name,
            "extraction_method": method,
            "processing_version": "rulebook-v2-contextual",
        }
        meta_entries.append(
            {
                "document_id": doc_id,
                "document_name": pdf.name,
                "source": f"RuleBook/{pdf.name}",
                "event_id": ev_id,
                "event_name": ev_name,
                "document_type": "rulebook",
                "file_type": "pdf",
                "page_count": len(pages),
                "chunk_count": len(chunks),
                "extraction_status": "success",
                "extraction_method": method,
            }
        )
        print(
            f"[OK    ] {pdf.name:<32} event={ev_name:<38} "
            f"method={method:<10} pages={len(pages)} chunks={len(chunks)}"
        )

    chunk_store.put_many(all_chunks_to_store)
    manifest_path = ROOT / "data" / "processed" / "ingestion_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps({"documents": manifest_docs}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    meta_manifest_path = ROOT / "data" / "processed" / "metadata" / "manifest.json"
    meta_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    meta_manifest_path.write_text(
        json.dumps(
            {
                "document_count": len(meta_entries),
                "successful": len(meta_entries),
                "empty_or_failed": 0,
                "documents": meta_entries,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n=== SUMMARY ===")
    print(
        json.dumps(
            {
                "source_folder": "RuleBook",
                "collection": settings.qdrant_collection_name,
                "namespace": settings.active_vector_namespace,
                "embedding_model": settings.embedding_model_name,
                "embedding_dimension": settings.embedding_dimension,
                "total_pdfs": len(pdfs),
                "text_extracted_pypdf": text_count,
                "ocr_extracted_gemini": ocr_count,
                "total_chunks": len(all_chunks_to_store),
                "total_vectors_upserted": total_vectors,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
