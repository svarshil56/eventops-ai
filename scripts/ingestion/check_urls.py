"""URL accessibility checker for event rulebooks and documents (EventOps AI Phase 1).

Performs polite HEAD/GET checks without bypassing authentication or access
controls. Flags Google Drive or auth-gated pages for manual download.

Usage:
    python scripts/ingestion/check_urls.py --input urls.txt --out data/processed/url_check.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def classify_url_status(status_code: int | None, final_url: str, content_type: str) -> str:
    """Classify whether a URL appears publicly accessible or requires manual intervention."""
    if status_code is None:
        return "unreachable"
    if status_code in (401, 403):
        return "auth_required"
    if status_code == 404:
        return "not_found"
    if status_code >= 400:
        return f"http_error_{status_code}"
    if "accounts.google.com" in final_url:
        return "auth_required"
    if "drive.google.com" in final_url and "text/html" in content_type:
        return "manual_review_drive_html"
    return "accessible"


def check_url(url: str, timeout: float = 10.0) -> dict[str, Any]:
    """Check accessibility of a single URL without bypassing restrictions."""
    req = Request(url, method="HEAD", headers={"User-Agent": "EventOps-AI-DocCheck/0.1"})
    try:
        with urlopen(req, timeout=timeout) as resp:  # noqa: S310 — CLI utility
            final_url = resp.geturl()
            content_type = resp.headers.get("Content-Type", "")
            status = getattr(resp, "status", 200)
            return {
                "url": url,
                "status_code": status,
                "final_url": final_url,
                "content_type": content_type,
                "classification": classify_url_status(status, final_url, content_type),
            }
    except HTTPError as exc:
        return {
            "url": url,
            "status_code": exc.code,
            "final_url": url,
            "content_type": "",
            "classification": classify_url_status(exc.code, url, ""),
        }
    except URLError as exc:
        return {
            "url": url,
            "status_code": None,
            "final_url": url,
            "content_type": "",
            "classification": "unreachable",
            "error": str(exc.reason),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check public accessibility of document URLs.")
    parser.add_argument(
        "--input", type=Path, required=True, help="Text file with one URL per line."
    )
    parser.add_argument("--out", type=Path, required=True, help="Output JSON report path.")
    args = parser.parse_args()

    urls = [
        line.strip()
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    results = [check_url(u) for u in urls]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Checked {len(results)} URL(s). Report written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
