"""Safe demo reset command (`python -m app.demo.reset`).

Deletes ONLY `data/demo/.state/` and re-initializes the deterministic demo fixtures.
Never touches Neon, Pinecone, user documents, or .env credentials.
"""

from __future__ import annotations

import shutil

from app.demo.environment import DemoEnvironment, get_demo_environment, resolve_demo_root


def main() -> int:
    demo_root = resolve_demo_root()
    state_dir = demo_root / ".state"
    if state_dir.exists():
        shutil.rmtree(state_dir)
    get_demo_environment.cache_clear()
    env = DemoEnvironment(demo_root=demo_root)
    print(
        f"Demo environment reset complete.\n"
        f"  Documents indexed : {env.ingestion_report.documents_processed}\n"
        f"  Chunks generated  : {env.ingestion_report.chunks_generated}\n"
        f"  Active demo alerts: {len(env.alert_repository.list_active())}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
