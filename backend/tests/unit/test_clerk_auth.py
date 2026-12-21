"""Unit tests for Clerk RS256 JWT authentication and route protection."""

from __future__ import annotations

import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.auth import (
    AuthenticatedUser,
    extract_bearer_token,
    require_auth,
    require_operator,
    verify_clerk_token,
)
from app.core.config import Settings, get_settings
from app.main import create_app


def _generate_rsa_keypair() -> tuple[Any, Any]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def _sign_token(private_key: Any, claims: dict[str, Any]) -> str:
    return jwt.encode(claims, private_key, algorithm="RS256")


def test_extract_bearer_token() -> None:
    assert extract_bearer_token(None) is None
    assert extract_bearer_token("Basic abc123") is None
    assert extract_bearer_token("Bearer   ") is None
    assert extract_bearer_token("Bearer my.jwt.token") == "my.jwt.token"
    assert extract_bearer_token("bearer my.jwt.token") == "my.jwt.token"


def test_verify_clerk_token_valid_and_metadata() -> None:
    private_key, public_key = _generate_rsa_keypair()
    settings = Settings(
        _env_file=None,
        clerk_auth_enabled=True,
        clerk_jwks_url="https://clerk.example.test/.well-known/jwks.json",
        clerk_issuer="https://clerk.example.test",
        clerk_authorized_parties="http://localhost:3000",
    )
    now = int(time.time())
    token = _sign_token(
        private_key,
        {
            "sub": "user_2abc123",
            "sid": "sess_456",
            "email": "organiser@example.test",
            "iss": "https://clerk.example.test",
            "azp": "http://localhost:3000",
            "exp": now + 300,
            "metadata": {"role": "admin"},
        },
    )

    user = verify_clerk_token(token, settings, signing_key=public_key)
    assert user.user_id == "user_2abc123"
    assert user.session_id == "sess_456"
    assert user.email == "organiser@example.test"
    assert user.role == "admin"
    assert user.auth_method == "clerk_jwt"


def test_verify_clerk_token_rejects_expired_wrong_issuer_and_azp() -> None:
    private_key, public_key = _generate_rsa_keypair()
    settings = Settings(
        _env_file=None,
        clerk_auth_enabled=True,
        clerk_jwks_url="https://clerk.example.test/.well-known/jwks.json",
        clerk_issuer="https://clerk.example.test",
        clerk_authorized_parties="http://localhost:3000",
    )
    now = int(time.time())

    expired = _sign_token(
        private_key,
        {
            "sub": "user_1",
            "iss": "https://clerk.example.test",
            "azp": "http://localhost:3000",
            "exp": now - 10,
        },
    )
    with pytest.raises(HTTPException) as exc:
        verify_clerk_token(expired, settings, signing_key=public_key)
    assert exc.value.status_code == 401

    wrong_iss = _sign_token(
        private_key,
        {
            "sub": "user_1",
            "iss": "https://evil.example.test",
            "azp": "http://localhost:3000",
            "exp": now + 300,
        },
    )
    with pytest.raises(HTTPException) as exc:
        verify_clerk_token(wrong_iss, settings, signing_key=public_key)
    assert exc.value.status_code == 401

    wrong_azp = _sign_token(
        private_key,
        {
            "sub": "user_1",
            "iss": "https://clerk.example.test",
            "azp": "https://evil.example.test",
            "exp": now + 300,
        },
    )
    with pytest.raises(HTTPException) as exc:
        verify_clerk_token(wrong_azp, settings, signing_key=public_key)
    assert exc.value.status_code == 401


def test_require_auth_demo_bypass_and_fail_closed_when_misconfigured() -> None:
    demo = Settings(_env_file=None, demo_mode=True, clerk_auth_enabled=True)
    assert require_auth(demo, authorization=None).auth_method == "demo_mode"

    misconfigured = Settings(_env_file=None, app_env="production", clerk_auth_enabled=True)
    with pytest.raises(HTTPException) as exc:
        require_auth(misconfigured, authorization="Bearer fake.token.value")
    assert exc.value.status_code == 503


@pytest.mark.parametrize("environment", ["production", "staging"])
def test_unconfigured_auth_fails_closed_in_deployed_environments(environment: str) -> None:
    settings = Settings(
        _env_file=None,
        app_env=environment,
        clerk_auth_enabled=False,
        clerk_jwks_url=None,
    )
    with pytest.raises(HTTPException) as exc:
        require_auth(settings, authorization=None)
    assert exc.value.status_code == 503


def test_diagnostics_require_admin_in_production() -> None:
    settings = Settings(_env_file=None, app_env="production", demo_mode=False)
    user = AuthenticatedUser(user_id="participant")
    with pytest.raises(HTTPException) as exc:
        require_operator(user, settings)
    assert exc.value.status_code == 403
    admin = AuthenticatedUser(user_id="organiser", role="org:admin")
    assert require_operator(admin, settings) == admin


def test_protected_routes_return_401_when_clerk_enabled_and_token_missing() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="production",
        clerk_auth_enabled=True,
        clerk_jwks_url="https://clerk.example.test/.well-known/jwks.json",
    )
    client = TestClient(app)

    # Public health endpoint remains accessible
    assert client.get("/health").status_code == 200

    # Protected routes strictly reject unauthenticated requests
    assert client.post("/api/assistant/query", json={"question": "Hi"}).status_code == 401
    assert client.post("/api/intelligence/query", json={"question": "Hi"}).status_code == 401
    assert client.post("/api/rag/search", json={"query": "rules"}).status_code == 401
    assert client.get("/api/alerts/active").status_code == 401
    assert client.get("/api/rag/uploads").status_code == 401
