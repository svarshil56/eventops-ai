"""Fail closed on unsafe deployed configurations without exposing credentials."""

from typing import Literal
from urllib.parse import parse_qs, urlsplit

from app.core.config import Settings


def _https_url(value: str, *, origin_only: bool = False) -> bool:
    try:
        url = urlsplit(value)
        return bool(
            url.scheme == "https"
            and url.hostname
            and not _is_placeholder(url.hostname)
            and not url.username
            and not url.password
            and not url.query
            and not url.fragment
            and (not origin_only or not url.path)
            and url.hostname not in {"localhost", "127.0.0.1", "::1"}
        )
    except ValueError:
        return False


def _postgres_url_uses_tls(value: str) -> bool:
    try:
        url = urlsplit(value)
        sslmodes = {mode.lower() for mode in parse_qs(url.query).get("sslmode", [])}
        return bool(
            url.scheme in {"postgres", "postgresql"}
            and url.hostname
            and not _is_placeholder(url.hostname)
            and url.hostname not in {"localhost", "127.0.0.1", "::1"}
            and sslmodes.intersection({"require", "verify-ca", "verify-full"})
        )
    except ValueError:
        return False


def _is_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(
        marker in lowered
        for marker in ("replace", "example.org", "example.com", "example.net", "${")
    )


def validate_deployment(settings: Settings, *, role: Literal["api", "worker"] = "api") -> None:
    """Reject unsafe staging and production startup settings."""
    if settings.app_env not in {"staging", "production"}:
        return
    errors: list[str] = []
    for name, value in (
        ("DATABASE_URL", settings.database_url),
        ("STATE_DATABASE_URL", settings.state_database_url),
        ("MIGRATION_DATABASE_URL", settings.migration_database_url),
    ):
        if value and not _postgres_url_uses_tls(value.get_secret_value()):
            errors.append(f"{name} must target remote PostgreSQL with TLS enabled")
    if settings.vector_store_provider == "qdrant" and not _https_url(
        settings.qdrant_url or ""
    ):
        errors.append("QDRANT_URL must be an HTTPS URL")
    if settings.vector_store_provider == "qdrant" and (
        not settings.qdrant_api_key
        or _is_placeholder(settings.qdrant_api_key.get_secret_value())
    ):
        errors.append("QDRANT_API_KEY is required for the remote Qdrant service")
    if settings.app_env == "production" and any(
        marker in settings.qdrant_namespace.lower() for marker in ("dev", "staging")
    ):
        errors.append("QDRANT_NAMESPACE must be dedicated to production")
    if settings.demo_mode or settings.app_debug:
        errors.append("DEMO_MODE and APP_DEBUG must be false")
    if not settings.clerk_auth_enabled:
        errors.append("CLERK_AUTH_ENABLED must be true")
    if not _https_url(settings.clerk_jwks_url or "") or not _https_url(settings.clerk_issuer or ""):
        errors.append("CLERK_JWKS_URL and CLERK_ISSUER must be HTTPS URLs")
    elif _is_placeholder(settings.clerk_jwks_url or "") or _is_placeholder(
        settings.clerk_issuer or ""
    ):
        errors.append("CLERK_JWKS_URL and CLERK_ISSUER must use the real Clerk application")
    if not settings.clerk_authorized_party_list or not all(
        _https_url(origin, origin_only=True) for origin in settings.clerk_authorized_party_list
    ):
        errors.append("CLERK_AUTHORIZED_PARTIES must contain HTTPS origins")
    if not settings.cors_origin_list or not all(
        _https_url(origin, origin_only=True) for origin in settings.cors_origin_list
    ):
        errors.append("CORS_ORIGINS must contain HTTPS origins")
    if not set(settings.cors_origin_list).issubset(settings.clerk_authorized_party_list):
        errors.append("CORS_ORIGINS must be included in CLERK_AUTHORIZED_PARTIES")
    if not settings.database_url or not settings.database_url.get_secret_value():
        errors.append("DATABASE_URL is required")
    if not settings.state_database_url or not settings.state_database_url.get_secret_value():
        errors.append("STATE_DATABASE_URL is required for durable application state")
    if role == "api":
        for name, secret in (
            ("RAG_ADMIN_API_KEY", settings.rag_admin_api_key),
            ("ALERT_ADMIN_API_KEY", settings.alert_admin_api_key),
            ("METRICS_TOKEN", settings.metrics_token),
        ):
            if (
                not secret
                or len(secret.get_secret_value()) < 32
                or _is_placeholder(secret.get_secret_value())
            ):
                errors.append(f"{name} must contain at least 32 characters")
        if not settings.gemini_api_key and not settings.hf_token:
            errors.append("GEMINI_API_KEY or HF_TOKEN is required for answer generation")
    if not settings.vector_store_configured:
        errors.append("the selected vector store must be configured")
    if (
        settings.embedding_provider == "gemini"
        and not settings.gemini_api_key
    ):
        errors.append("GEMINI_API_KEY is required for Gemini embeddings")
    if settings.rag_chunk_overlap_tokens >= settings.rag_chunk_size_tokens:
        errors.append("RAG_CHUNK_OVERLAP_TOKENS must be smaller than RAG_CHUNK_SIZE_TOKENS")
    if errors:
        raise RuntimeError("Unsafe deployment configuration: " + "; ".join(errors))
