"""Health check endpoint."""

import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Header, HTTPException, Response, status
from fastapi.responses import PlainTextResponse

from app.api.dependencies import SettingsDep
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(settings: SettingsDep) -> HealthResponse:
    """Return basic service health and metadata without exposing secrets."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
    )


@router.get("/ready", summary="Deployment readiness probe")
def readiness(settings: SettingsDep, response: Response) -> dict[str, str]:
    """Check dependencies without exposing connection details."""
    from app.core.readiness import check_readiness

    ready = check_readiness(settings)
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    response.headers["Cache-Control"] = "no-store"
    return {"status": "ready" if ready else "not_ready"}


@router.get("/metrics", include_in_schema=False, response_class=PlainTextResponse)
def metrics(settings: SettingsDep, authorization: str | None = Header(default=None)) -> str:
    from app.core.metrics import render_metrics

    token = settings.metrics_token.get_secret_value() if settings.metrics_token else ""
    if (
        not token
        or not authorization
        or not secrets.compare_digest(authorization, f"Bearer {token}")
    ):
        raise HTTPException(status_code=404)
    output = render_metrics()
    if settings.state_database_url:
        from time import time

        from app.core.state_store import PostgresStateStore

        try:
            state = PostgresStateStore(settings, f"monitor:{settings.active_vector_namespace}")
            heartbeat = state.get("heartbeat") or {}
            age = time() - heartbeat["timestamp"] if "timestamp" in heartbeat else -1
        except Exception:  # noqa: BLE001 — report an unavailable heartbeat to monitoring
            age = -1
        output += "# TYPE saarthi_worker_heartbeat_age_seconds gauge\n"
        output += f"saarthi_worker_heartbeat_age_seconds {age:.3f}\n"
    return output
