"""Validate a production env file offline without printing secret values."""

import argparse
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from dotenv import dotenv_values

from app.core.config import Settings
from app.core.deployment import validate_deployment

REQUIRED = (
    "SAARTHI_ENV_FILE",
    "APP_ENV",
    "APP_DEBUG",
    "DEMO_MODE",
    "SITE_URL",
    "NEXT_PUBLIC_API_URL",
    "NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY",
    "CLERK_SECRET_KEY",
    "CLERK_AUTH_ENABLED",
    "CLERK_JWKS_URL",
    "CLERK_ISSUER",
    "CLERK_AUTHORIZED_PARTIES",
    "CORS_ORIGINS",
    "DATABASE_URL",
    "STATE_DATABASE_URL",
    "VECTOR_STORE_PROVIDER",
    "QDRANT_URL",
    "QDRANT_API_KEY",
    "QDRANT_COLLECTION_NAME",
    "QDRANT_NAMESPACE",
    "EMBEDDING_PROVIDER",
    "EMBEDDING_MODEL_NAME",
    "EMBEDDING_DIMENSION",
    "GEMINI_API_KEY",
    "RAG_ADMIN_API_KEY",
    "ALERT_ADMIN_API_KEY",
    "METRICS_TOKEN",
)


def check(path: Path) -> list[str]:
    if not path.is_file():
        return ["Production environment file is missing."]
    values = dotenv_values(path, interpolate=False)
    errors = []
    for name in REQUIRED:
        value = values.get(name) or ""
        if not value or any(
            marker in value.lower()
            for marker in ("replace", "example.org", "example.com", "example.net", "${")
        ):
            errors.append(f"{name} is missing or contains a placeholder.")
    if values.get("APP_ENV") != "production":
        errors.append("APP_ENV must be production.")
    if values.get("SAARTHI_ENV_FILE") != ".env.production":
        errors.append("SAARTHI_ENV_FILE must be .env.production.")
    if values.get("VECTOR_STORE_PROVIDER") != "qdrant":
        errors.append("VECTOR_STORE_PROVIDER must be qdrant for this deployment.")
    if any(word in (values.get("QDRANT_NAMESPACE") or "").lower() for word in ("dev", "staging")):
        errors.append("QDRANT_NAMESPACE must identify a dedicated production index.")
    if not (values.get("NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY") or "").startswith("pk_live_"):
        errors.append("A live Clerk publishable key is required.")
    if not (values.get("CLERK_SECRET_KEY") or "").startswith("sk_live_"):
        errors.append("A live Clerk secret key is required.")
    for name in ("SITE_URL", "NEXT_PUBLIC_API_URL", "QDRANT_URL"):
        try:
            url = urlsplit(values.get(name) or "")
            if (
                url.scheme != "https"
                or not url.hostname
                or url.username
                or url.password
                or url.hostname in {"localhost", "127.0.0.1", "::1"}
                or url.query
                or url.fragment
                or (name != "QDRANT_URL" and url.path not in {"", "/"})
            ):
                errors.append(f"{name} must be a public HTTPS URL.")
        except ValueError:
            errors.append(f"{name} must be a valid HTTPS URL.")
    for name in ("DATABASE_URL", "STATE_DATABASE_URL"):
        try:
            url = urlsplit(values.get(name) or "")
            if (
                url.scheme not in {"postgres", "postgresql"}
                or not url.hostname
                or url.hostname in {"localhost", "127.0.0.1", "::1"}
                or not set(parse_qs(url.query).get("sslmode", []))
                & {"require", "verify-ca", "verify-full"}
            ):
                errors.append(f"{name} must target remote PostgreSQL with TLS enabled.")
        except ValueError:
            errors.append(f"{name} must be a valid PostgreSQL URL.")
    for name in ("RAG_ADMIN_API_KEY", "ALERT_ADMIN_API_KEY", "METRICS_TOKEN"):
        if len(values.get(name) or "") < 32:
            errors.append(f"{name} must contain at least 32 characters.")
    try:
        settings = Settings(_env_file=None, **{k: v for k, v in values.items() if v is not None})
        validate_deployment(settings)
    except RuntimeError as exc:
        errors.append(str(exc))
    except Exception:
        errors.append("Backend settings could not be validated; review field types.")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("env_file", type=Path)
    args = parser.parse_args()
    errors = check(args.env_file)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        raise SystemExit(1)
    print("Offline production configuration checks passed. No services were contacted.")


if __name__ == "__main__":
    main()
