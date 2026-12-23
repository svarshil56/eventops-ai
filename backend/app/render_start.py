"""Render Free-compatible container entrypoint: optional guarded migrate, then uvicorn."""

from __future__ import annotations

import os
import subprocess
import sys


def main() -> None:
    if os.environ.get("MIGRATION_DATABASE_URL", "").strip():
        state_db = os.environ.get("STATE_DB_NAME", "saarthi_staging").strip()
        print(f"MIGRATION_DATABASE_URL detected; running guarded migrations for '{state_db}'...")
        result = subprocess.run(
            [sys.executable, "-m", "app.render_ops", "migrate", "--confirm-state-db", state_db],
            check=False,
        )
        if result.returncode != 0:
            print("Migration failed; aborting startup before serving traffic.", file=sys.stderr)
            raise SystemExit(result.returncode)
    else:
        print("MIGRATION_DATABASE_URL not set; skipping migrations and starting API.")

    port = os.environ.get("PORT", "8000")
    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            port,
            "--no-access-log",
        ],
    )


if __name__ == "__main__":
    main()
