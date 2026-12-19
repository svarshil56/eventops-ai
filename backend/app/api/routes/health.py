"""Health check endpoint."""

from datetime import UTC, datetime

from fastapi import APIRouter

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
