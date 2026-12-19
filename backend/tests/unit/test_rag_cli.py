"""Unit tests for the document ingestion CLI (Task 1)."""

from pathlib import Path

from app.rag.ingestion.cli import format_report, main
from app.rag.models import IngestionReport


def test_cli_status_when_manifest_missing(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("RAG_INGEST_MANIFEST_PATH", str(tmp_path / "missing.json"))
    from app.core.config import get_settings

    get_settings.cache_clear()
    exit_code = main(["--status"])
    get_settings.cache_clear()

    assert exit_code == 0
    assert "No ingestion manifest found" in capsys.readouterr().out


def test_cli_dry_run_reports_statistics_without_pinecone(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    docs_dir = tmp_path / "documents" / "rulebooks"
    docs_dir.mkdir(parents=True)
    (docs_dir / "rules.md").write_text("Team size is 4. Bring valid ID card.", encoding="utf-8")

    monkeypatch.setenv("RAG_INGEST_MANIFEST_PATH", str(tmp_path / "manifest.json"))
    monkeypatch.setenv("RAG_CHUNK_STORE_PATH", str(tmp_path / "chunks.json"))
    from app.core.config import get_settings

    get_settings.cache_clear()
    exit_code = main(["--source", str(tmp_path / "documents"), "--dry-run"])
    get_settings.cache_clear()

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "DRY RUN" in out
    assert "Documents discovered : 1" in out
    assert "Total chunks created : 1" in out
    assert "Total vectors upsert : 0" in out
    assert not (tmp_path / "manifest.json").exists()


def test_format_report_includes_all_counters() -> None:
    report = IngestionReport(
        documents_discovered=3,
        documents_processed=3,
        documents_ingested=1,
        documents_skipped=1,
        documents_failed=1,
        pages_extracted=5,
        chunks_generated=8,
        embeddings_generated=8,
        vectors_upserted=8,
    )
    rendered = format_report(report)
    assert "Documents discovered : 3" in rendered
    assert "Documents skipped    : 1" in rendered
    assert "Total pages extracted: 5" in rendered
    assert "Total vectors upsert : 8" in rendered
