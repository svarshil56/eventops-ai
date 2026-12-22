#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== i.FEST SAARTHI Isolated Demo Launcher ==="
export APP_ENV="demo"
export DEMO_MODE="true"
export DATABASE_URL=""
export PINECONE_API_KEY=""
export PINECONE_INDEX_NAME=""
export HF_TOKEN=""
export NEXT_PUBLIC_DEMO_MODE="true"
export NEXT_PUBLIC_API_URL="http://localhost:8000"

cd "$REPO_ROOT/backend"
if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi

echo "Initializing predictable demo fixtures..."
"$PY" -m app.demo.reset

echo "Starting backend on http://localhost:8000 and frontend on http://localhost:3000"
echo "Press Ctrl+C to stop both processes."

"$PY" -m uvicorn app.main:app --port 8000 &
BACK_PID=$!

cd "$REPO_ROOT/frontend"
npm run dev &
FRONT_PID=$!

trap 'kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true' EXIT INT TERM
wait
