"""Non-destructive Pinecone verification script (EventOps AI).

Never creates, deletes, or recreates indexes and never upserts test vectors.
"""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv


def verify_pinecone(
    api_key: str | None = None,
    index_name: str | None = None,
    namespace: str | None = None,
    expected_dimension: int | None = None,
) -> dict[str, Any]:
    """Authenticate, check index existence, dimension/metric, and safe read-only stats."""
    key = (api_key if api_key is not None else os.getenv("PINECONE_API_KEY", "")).strip()
    idx_name = (
        index_name if index_name is not None else os.getenv("PINECONE_INDEX_NAME", "")
    ).strip()
    ns = (namespace if namespace is not None else os.getenv("PINECONE_NAMESPACE", "eventops-dev"))

    if not key or not idx_name:
        return {
            "component": "Pinecone",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "PINECONE_API_KEY and/or PINECONE_INDEX_NAME not configured.",
        }

    try:
        from pinecone import Pinecone
    except ImportError:
        return {
            "component": "Pinecone",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": "pinecone package is not installed (install backend/requirements-rag.txt).",
        }

    try:
        pc = Pinecone(api_key=key)
        existing = {idx["name"] for idx in pc.list_indexes()}
        if idx_name not in existing:
            return {
                "component": "Pinecone",
                "status": "FAILED",
                "detail_status": "FAILED",
                "message": f"Configured index '{idx_name}' does not exist.",
            }

        desc = pc.describe_index(idx_name)
        dim = int(desc["dimension"])
        metric = str(desc.get("metric", "unknown"))
        if expected_dimension is not None and dim != expected_dimension:
            return {
                "component": "Pinecone",
                "status": "FAILED",
                "detail_status": "DEGRADED",
                "message": (
                    f"Index dimension mismatch: index={dim}, expected={expected_dimension}."
                ),
            }

        stats = pc.Index(idx_name).describe_index_stats()
        total_vectors = (
            stats.get("total_vector_count", 0)
            if isinstance(stats, dict)
            else getattr(stats, "total_vector_count", 0)
        )
        return {
            "component": "Pinecone",
            "status": "PASSED",
            "detail_status": "OPERATIONAL",
            "message": "Authenticated and verified index metadata (read-only).",
            "details": {
                "index_name": idx_name,
                "namespace": ns,
                "dimension": dim,
                "metric": metric,
                "total_vector_count": total_vectors,
            },
        }
    except Exception as exc:  # noqa: BLE001 — never expose API key in errors
        return {
            "component": "Pinecone",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": f"Pinecone verification failed ({type(exc).__name__}).",
        }


def main() -> int:
    load_dotenv()
    result = verify_pinecone()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in ("PASSED", "PENDING") else 1


if __name__ == "__main__":
    raise SystemExit(main())
