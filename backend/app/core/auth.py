"""Clerk JWT authentication and FastAPI dependency guards for SAARTHI."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, Header, HTTPException, status
from jwt import InvalidTokenError, PyJWKClient

from app.api.dependencies import SettingsDep
from app.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified identity extracted from a Clerk session JWT or demo/dev bypass."""

    user_id: str
    session_id: str | None = None
    email: str | None = None
    role: str | None = None
    auth_method: str = "clerk_jwt"


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    """Return a cached PyJWKClient for the given Clerk JWKS URL."""
    return PyJWKClient(jwks_url, cache_keys=True, lifespan=300, timeout=5)


def extract_bearer_token(authorization: str | None) -> str | None:
    """Extract the raw token from an `Authorization: Bearer <token>` header."""
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def verify_clerk_token(
    token: str,
    settings: Settings,
    *,
    signing_key: Any | None = None,
) -> AuthenticatedUser:
    """Verify a Clerk RS256 session JWT and return the authenticated user.

    `signing_key` is optional and intended for deterministic unit tests.
    """
    jwks_url = (settings.clerk_jwks_url or "").strip()
    if signing_key is None:
        if not jwks_url:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Clerk authentication is enabled but CLERK_JWKS_URL is not configured.",
            )
        try:
            key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token).key
        except Exception as exc:  # noqa: BLE001 — fail closed on JWKS/network errors
            logger.warning("Clerk JWKS signing key lookup failed: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
    else:
        key = signing_key

    options = {"require": ["exp", "sub"], "verify_aud": False}
    decode_kwargs: dict[str, Any] = {
        "algorithms": ["RS256"],
        "options": options,
    }
    issuer = (settings.clerk_issuer or "").strip()
    if issuer:
        decode_kwargs["issuer"] = issuer

    try:
        claims = jwt.decode(token, key, **decode_kwargs)
    except InvalidTokenError as exc:
        logger.info("Rejected invalid Clerk JWT: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    authorized_parties = settings.clerk_authorized_party_list
    if authorized_parties:
        azp = claims.get("azp")
        if not isinstance(azp, str) or azp not in authorized_parties:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token authorized party (azp) is not allowed.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    user_id = claims.get("sub")
    if not isinstance(user_id, str) or not user_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing subject claim.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    role = None
    metadata = claims.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("role"), str):
        role = metadata["role"]
    elif isinstance(claims.get("org_role"), str):
        role = claims["org_role"]

    return AuthenticatedUser(
        user_id=user_id,
        session_id=claims.get("sid") if isinstance(claims.get("sid"), str) else None,
        email=claims.get("email") if isinstance(claims.get("email"), str) else None,
        role=role,
        auth_method="clerk_jwt",
    )


def require_auth(
    settings: SettingsDep,
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    """FastAPI dependency enforcing Clerk authentication when enabled.

    - Demo mode (`DEMO_MODE=true` / `APP_ENV=demo`): explicitly allowed without Clerk.
    - When `CLERK_AUTH_ENABLED=true` or `CLERK_JWKS_URL` is configured:
      strictly requires a valid Clerk RS256 Bearer JWT and fails closed otherwise.
    - Local dev/test with Clerk unconfigured: allows requests as `local_dev`.
    """
    if settings.app_env in {"production", "staging"} and settings.demo_mode:
        raise HTTPException(status_code=503, detail="Invalid deployment configuration.")
    if settings.demo_mode or settings.app_env == "demo":
        return AuthenticatedUser(user_id="demo-user", auth_method="demo_mode")

    if not settings.is_clerk_enforced:
        if settings.app_env in {"production", "staging"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication is not configured.",
            )
        return AuthenticatedUser(user_id="local-dev", auth_method="unconfigured_dev")

    token = extract_bearer_token(authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return verify_clerk_token(token, settings)


CurrentUserDep = Annotated[AuthenticatedUser, Depends(require_auth)]


def require_operator(user: CurrentUserDep, settings: SettingsDep) -> AuthenticatedUser:
    """Restrict operational diagnostics to administrators in deployed environments."""
    if (
        settings.app_env in {"production", "staging"}
        and not settings.demo_mode
        and user.role not in {"admin", "org:admin"}
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return user


OperatorDep = Annotated[AuthenticatedUser, Depends(require_operator)]
