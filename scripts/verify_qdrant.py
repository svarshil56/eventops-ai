"""Read-only Qdrant verification script for EventOps AI.

Verifies QDRANT_URL / QDRANT_API_KEY connectivity and collection metadata without
modifying, creating, or deleting any collection or vectors.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402


def main() -> None:
    settings = get_settings()
    url = (settings.qdrant_url or "").strip()
    collection = (settings.qdrant_collection_name or "").strip()
    if not url or not collection:
        print(
            json.dumps(
                {
                    "service": "qdrant",
                    "status": "pending_credentials",
                    "message": "Set QDRANT_URL and QDRANT_COLLECTION_NAME in .env.",
                },
                indent=2,
            )
        )
        return

    from qdrant_client import QdrantClient

    api_key = settings.qdrant_api_key.get_secret_value() if settings.qdrant_api_key else None
    client = QdrantClient(url=url, api_key=api_key, timeout=15.0)
    try:
        exists = client.collection_exists(collection)
        if not exists:
            print(
                json.dumps(
                    {
                        "service": "qdrant",
                        "status": "collection_missing",
                        "collection": collection,
                        "message": "Authenticated, but collection does not exist yet.",
                    },
                    indent=2,
                )
            )
            return

        info = client.get_collection(collection)
        vectors_cfg = getattr(info.config.params, "vectors", None)
        print(
            json.dumps(
                {
                    "service": "qdrant",
                    "status": "operational",
                    "collection": collection,
                    "points_count": info.points_count,
                    "vector_size": getattr(vectors_cfg, "size", None),
                    "distance": str(getattr(vectors_cfg, "distance", "")),
                    "namespace": settings.qdrant_namespace,
                },
                indent=2,
            )
        )
    except Exception as exc:  # noqa: BLE001 — never print API keys
        print(
            json.dumps(
                {
                    "service": "qdrant",
                    "status": "error",
                    "error_type": type(exc).__name__,
                },
                indent=2,
            )
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
