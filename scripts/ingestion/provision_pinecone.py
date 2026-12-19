"""Explicit Pinecone index provisioning script for EventOps AI (Phase 2).

Never deletes or recreates an existing index. Dynamically detects the embedding
dimension from the configured Sentence Transformers model before creating a new
serverless cosine index.

Usage:
    python scripts/ingestion/provision_pinecone.py --cloud aws --region us-east-1
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv


def main() -> int:
    parser = argparse.ArgumentParser(description="Provision Pinecone index explicitly.")
    parser.add_argument("--cloud", default="aws", help="Serverless cloud provider.")
    parser.add_argument("--region", default="us-east-1", help="Serverless region.")
    parser.add_argument(
        "--metric",
        default="cosine",
        choices=["cosine", "dotproduct", "euclidean"],
        help="Similarity metric matching embedding normalization.",
    )
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv("PINECONE_API_KEY", "").strip()
    index_name = os.getenv("PINECONE_INDEX_NAME", "").strip()
    model_name = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2").strip()

    if not api_key or not index_name:
        print(
            "PINECONE_API_KEY and PINECONE_INDEX_NAME must be set in .env before provisioning.",
            file=sys.stderr,
        )
        return 2

    from pinecone import Pinecone, ServerlessSpec
    from sentence_transformers import SentenceTransformer

    pc = Pinecone(api_key=api_key)
    existing = {idx["name"] for idx in pc.list_indexes()}
    if index_name in existing:
        desc = pc.describe_index(index_name)
        print(
            f"Index '{index_name}' already exists (dimension={desc['dimension']}, "
            f"metric={desc['metric']}). No destructive action taken."
        )
        return 0

    model = SentenceTransformer(model_name)
    dimension = int(model.get_sentence_embedding_dimension())
    print(f"Creating index '{index_name}' (dimension={dimension}, metric={args.metric})...")
    pc.create_index(
        name=index_name,
        dimension=dimension,
        metric=args.metric,
        spec=ServerlessSpec(cloud=args.cloud, region=args.region),
    )
    print(f"Index '{index_name}' created successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
