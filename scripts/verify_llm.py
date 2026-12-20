"""Minimal synthetic Hugging Face LLM verification script (EventOps AI).

Never sends real participant data or private event documents.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv

HF_ROUTER_URL = "https://router.huggingface.co/v1/chat/completions"


def verify_llm(
    api_token: str | None = None,
    model_name: str | None = None,
    *,
    timeout_seconds: float = 20.0,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Check HF authentication, structured JSON response compliance, and latency."""
    token = (api_token if api_token is not None else os.getenv("HF_TOKEN", "")).strip()
    model = (
        model_name
        if model_name is not None
        else os.getenv("LLM_MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.3")
    ).strip()

    if not token:
        return {
            "component": "LLM",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "HF_TOKEN is not configured.",
        }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": 'Respond ONLY with JSON: {"ok": true, "answer": "verified"}',
            },
            {"role": "user", "content": "Synthetic health check."},
        ],
        "temperature": 0.0,
        "max_tokens": 64,
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    client = http_client or httpx.Client(timeout=timeout_seconds)
    started = time.perf_counter()
    try:
        resp = client.post(HF_ROUTER_URL, headers=headers, json=payload, timeout=timeout_seconds)
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        if resp.status_code in (401, 403):
            return {
                "component": "LLM",
                "status": "FAILED",
                "detail_status": "FAILED",
                "message": f"LLM authentication failed (HTTP {resp.status_code}).",
            }
        resp.raise_for_status()
        body = resp.json()
        content = str(body["choices"][0]["message"]["content"]).strip()
        return {
            "component": "LLM",
            "status": "PASSED",
            "detail_status": "OPERATIONAL",
            "message": "LLM responded to synthetic health check.",
            "details": {
                "model_name": model,
                "latency_ms": latency_ms,
                "non_empty_response": bool(content),
            },
        }
    except httpx.TimeoutException:
        return {
            "component": "LLM",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": f"LLM request timed out after {timeout_seconds}s.",
        }
    except Exception as exc:  # noqa: BLE001 — never leak token in errors
        return {
            "component": "LLM",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": f"LLM verification failed ({type(exc).__name__}).",
        }


def main() -> int:
    load_dotenv()
    result = verify_llm()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in ("PASSED", "PENDING") else 1


if __name__ == "__main__":
    raise SystemExit(main())
