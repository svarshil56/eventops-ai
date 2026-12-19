"""Unit tests for the URL accessibility classifier."""

import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "ingestion" / "check_urls.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_urls", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_classify_url_status() -> None:
    mod = _load_module()
    assert mod.classify_url_status(200, "https://example.com/rules.pdf", "application/pdf") == (
        "accessible"
    )
    assert mod.classify_url_status(403, "https://example.com/private.pdf", "") == "auth_required"
    assert (
        mod.classify_url_status(200, "https://accounts.google.com/signin", "text/html")
        == "auth_required"
    )
    assert (
        mod.classify_url_status(200, "https://drive.google.com/file/d/123/view", "text/html")
        == "manual_review_drive_html"
    )
    assert mod.classify_url_status(404, "https://example.com/missing.pdf", "") == "not_found"
    assert mod.classify_url_status(None, "https://example.com/down", "") == "unreachable"
