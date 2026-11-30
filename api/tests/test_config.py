import pytest
from fastapi.testclient import TestClient

from app.config import GEMINI_KEY_PLACEHOLDER, Settings, get_settings, settings_errors
from app.main import app


@pytest.mark.parametrize("key", [None, "", "   ", GEMINI_KEY_PLACEHOLDER])
def test_missing_or_placeholder_gemini_key_is_an_error(key):
    errors = settings_errors(Settings(_env_file=None, gemini_api_key=key))
    assert len(errors) == 1
    assert "GEMINI_API_KEY" in errors[0]


def test_real_gemini_key_is_fine():
    assert settings_errors(Settings(_env_file=None, gemini_api_key="real-key")) == []


def test_startup_fails_without_a_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI_KEY_PLACEHOLDER)
    get_settings.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
            with TestClient(app):  # entering the context runs the lifespan
                pass
    finally:
        get_settings.cache_clear()
