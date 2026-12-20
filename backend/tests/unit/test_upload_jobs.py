"""Unit tests for async multipart document upload and job status endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.demo.environment import get_demo_environment
from app.main import create_app
from app.rag.ingestion.jobs import sanitize_upload_filename


def test_sanitize_upload_filename_prevents_path_traversal() -> None:
    assert sanitize_upload_filename("../../etc/passwd") == "passwd"
    assert sanitize_upload_filename("rules;rm -rf.pdf") == "rules_rm -rf.pdf"


def test_upload_validation_and_demo_background_processing() -> None:
    get_demo_environment.cache_clear()
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="demo",
        demo_mode=True,
        rag_max_file_size_mb=1,
    )
    client = TestClient(app)

    # Unsupported extension rejected
    bad = client.post(
        "/api/rag/upload",
        files={"file": ("malware.exe", b"nope", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Empty file rejected
    empty = client.post(
        "/api/rag/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 400

    # Valid markdown file uploads asynchronously and completes in demo mode
    ok = client.post(
        "/api/rag/upload",
        files={
            "file": (
                "parking_policy.md",
                b"# Parking Policy\n\nParticipant parking is free in Lot C.",
                "text/markdown",
            )
        },
    )
    assert ok.status_code == 202
    job_id = ok.json()["job_id"]

    status_resp = client.get(f"/api/rag/uploads/{job_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "completed"
    assert status_resp.json()["chunks_created"] >= 1

    assert client.get("/api/rag/uploads/missing-job").status_code == 404
    get_demo_environment.cache_clear()
