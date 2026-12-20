"""Run all external integration checks safely and emit a secret-free Markdown report.

Usage:
    python scripts/verify_integrations.py
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from verify_embeddings import verify_embeddings  # noqa: E402
from verify_llm import verify_llm  # noqa: E402
from verify_neon import verify_neon  # noqa: E402
from verify_pinecone import verify_pinecone  # noqa: E402


def render_report_markdown(results: list[dict[str, Any]]) -> str:
    """Render secret-free Markdown integration verification report."""
    now = datetime.now(UTC).isoformat()
    lines = [
        "# EventOps AI — Integration Verification Report",
        "",
        f"Generated at: `{now}`",
        "",
        "| Component | Status | Detail State | Summary |",
        "|---|---|---|---|",
    ]
    for row in results:
        lines.append(
            f"| {row['component']} | **{row['status']}** | `{row['detail_status']}` "
            f"| {row['message']} |"
        )
    lines.extend(
        [
            "",
            "> `PENDING` means credentials or optional packages are not yet configured.",
            "> No secrets, API keys, or participant PII are included in this report.",
        ]
    )
    return "\n".join(lines) + "\n"


def derive_composite_results(base: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute composite readiness rows without claiming unverified pipelines pass."""
    neon = base["Neon"]
    pinecone = base["Pinecone"]
    embeddings = base["Embeddings"]
    llm = base["LLM"]

    def _combine(name: str, deps: list[dict[str, Any]], desc: str) -> dict[str, Any]:
        if all(d["status"] == "PASSED" for d in deps):
            return {
                "component": name,
                "status": "PENDING",
                "detail_status": "CONFIGURED_NOT_VERIFIED",
                "message": f"Dependencies passed; run full live smoke test for {desc}.",
            }
        if any(d["status"] == "FAILED" for d in deps):
            return {
                "component": name,
                "status": "FAILED",
                "detail_status": "DEGRADED",
                "message": f"Blocked by failing dependency for {desc}.",
            }
        return {
            "component": name,
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": f"Awaiting credentials/dependencies for {desc}.",
        }

    return [
        neon,
        pinecone,
        embeddings,
        llm,
        _combine("RAG", [pinecone, embeddings, llm], "retrieval and grounded answer"),
        _combine("SQL intelligence", [neon], "verified operational queries"),
        _combine("Combined pipeline", [neon, pinecone, embeddings, llm], "end-to-end workflow"),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify EventOps AI external integrations safely.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("reports/integration_verification_report.md"),
        help="Output Markdown report path.",
    )
    args = parser.parse_args()

    load_dotenv()
    emb_res = verify_embeddings()
    expected_dim = (emb_res.get("details") or {}).get("dimension")
    base = {
        "Neon": verify_neon(),
        "Pinecone": verify_pinecone(expected_dimension=expected_dim),
        "Embeddings": emb_res,
        "LLM": verify_llm(),
    }
    rows = derive_composite_results(base)
    markdown = render_report_markdown(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8")
    print(f"Wrote integration verification report to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
