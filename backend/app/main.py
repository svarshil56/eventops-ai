"""FastAPI application entry point for SAARTHI."""

import logging
import re
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import alerts, assistant, health, intelligence, rag, uploads
from app.core.config import get_settings
from app.core.deployment import validate_deployment
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.core.metrics import observe
from app.core.traffic import ApiTrafficMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown lifecycle."""
    settings = get_settings()
    validate_deployment(settings)
    configure_logging(debug=settings.app_debug)
    logger.info("Starting SAARTHI backend: %s", settings.safe_summary())
    yield
    logger.info("Shutting down SAARTHI backend")


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Event intelligence layer for RAG, live SQL metrics, and proactive alerts.",
        debug=settings.app_debug,
        lifespan=lifespan,
        docs_url=None if settings.app_env in {"production", "staging"} else "/docs",
        redoc_url=None if settings.app_env in {"production", "staging"} else "/redoc",
        openapi_url=None if settings.app_env in {"production", "staging"} else "/openapi.json",
    )

    if settings.app_env in {"production", "staging"}:
        app.add_middleware(
            ApiTrafficMiddleware,
            requests_per_minute=settings.api_requests_per_minute,
            max_concurrent=settings.api_max_concurrent_requests,
        )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Admin-API-Key", "X-Request-ID"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        supplied_id = request.headers.get("X-Request-ID", "")
        req_id = (
            supplied_id if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", supplied_id) else uuid.uuid4().hex
        )
        token = request_id_ctx.set(req_id)
        started = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                route = getattr(request.scope.get("route"), "path", "unmatched")
                observe(request.method, route, 500, time.perf_counter() - started)
                raise
            response.headers["X-Request-ID"] = req_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            if request.url.path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-store"
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            route = getattr(request.scope.get("route"), "path", "unmatched")
            observe(request.method, route, response.status_code, elapsed_ms / 1000)
            logger.info(
                "%s %s -> %d (%.2fms)",
                request.method,
                request.url.path,
                response.status_code,
                elapsed_ms,
            )
            return response
        finally:
            request_id_ctx.reset(token)

    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(rag.router)
    app.include_router(uploads.router)
    app.include_router(intelligence.router)
    app.include_router(alerts.router)
    app.include_router(assistant.router)

    return app


app = create_app()
