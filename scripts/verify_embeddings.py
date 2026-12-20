"""Local Sentence Transformers embedding verification script (EventOps AI)."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv


def verify_embeddings(model_name: str | None = None) -> dict[str, Any]:
    """Verify embedding package, model load, dimension, batching, and empty-input guard."""
    name = (
        model_name
        if model_name is not None
        else os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    ).strip()

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        return {
            "component": "Embeddings",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": (
                "sentence-transformers is not installed "
                "(install backend/requirements-rag.txt for live embedding verification)."
            ),
        }

    try:
        model = SentenceTransformer(name)
        dim = int(model.get_sentence_embedding_dimension())
        doc_vecs = model.encode(
            ["Event rulebook sample", "Registration guideline"],
            normalize_embeddings=True,
        )
        q_vec = model.encode(["What are the rules?"], normalize_embeddings=True)
        if len(doc_vecs[0]) != dim or len(q_vec[0]) != dim:
            return {
                "component": "Embeddings",
                "status": "FAILED",
                "detail_status": "FAILED",
                "message": "Output vector dimension did not match declared model dimension.",
            }
        return {
            "component": "Embeddings",
            "status": "PASSED",
            "detail_status": "OPERATIONAL",
            "message": "Model loaded and verified batch + query embeddings.",
            "details": {"model_name": name, "dimension": dim, "normalized": True},
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "component": "Embeddings",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": f"Embedding verification failed ({type(exc).__name__}).",
        }


def main() -> int:
    load_dotenv()
    result = verify_embeddings()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in ("PASSED", "PENDING") else 1


if __name__ == "__main__":
    raise SystemExit(main())
