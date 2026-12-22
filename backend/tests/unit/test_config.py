"""Unit tests for application configuration."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings_are_valid() -> None:
    settings = Settings(_env_file=None)
    assert settings.app_name == "i.FEST SAARTHI"
    assert settings.registration_warning_threshold == 85.0
    assert settings.rag_top_k == 5
    assert settings.cors_origin_list == ["http://localhost:3000"]


def test_safe_summary_never_exposes_secrets() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgres://user:supersecret@host/db",
        pinecone_api_key="pcsk_supersecret",
        hf_token="hf_supersecret",
    )
    summary = settings.safe_summary()
    rendered = str(summary)
    assert "supersecret" not in rendered
    assert summary["database_configured"] is True
    assert summary["pinecone_configured"] is True
    assert summary["llm_configured"] is True


def test_invalid_threshold_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, registration_warning_threshold=150.0)
