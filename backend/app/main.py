"""FastAPI application entry point for SAARTHI."""

import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import alerts, assistant, health, intelligence, rag, uploads
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown lifecycle."""
    settings = get_settings()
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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Admin-API-Key", "X-Request-ID"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        token = request_id_ctx.set(req_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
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
