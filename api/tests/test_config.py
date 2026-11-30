import logging

import pytest
from fastapi.testclient import TestClient

from app.config import GEMINI_KEY_PLACEHOLDER, Settings, get_settings, settings_warnings
from app.main import app


@pytest.mark.parametrize("key", [None, "", "   ", GEMINI_KEY_PLACEHOLDER])
def test_missing_or_placeholder_gemini_key_warns(key):
    warnings = settings_warnings(Settings(_env_file=None, gemini_api_key=key))
    assert len(warnings) == 1
    assert "GEMINI_API_KEY" in warnings[0]


def test_real_gemini_key_does_not_warn():
    assert settings_warnings(Settings(_env_file=None, gemini_api_key="real-key")) == []


def test_startup_logs_the_warning(monkeypatch, caplog):
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI_KEY_PLACEHOLDER)
    get_settings.cache_clear()
    try:
        with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
            with TestClient(app):  # entering the context runs the lifespan
                pass
    finally:
        get_settings.cache_clear()
    assert any("GEMINI_API_KEY" in r.getMessage() for r in caplog.records)
