from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# The value shipped in .env.example; treated the same as no key at all.
GEMINI_KEY_PLACEHOLDER = "your-gemini-api-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://marketmind:marketmind@localhost:5433/marketmind"
    # Comma-separated list of origins allowed to call the API from a browser.
    cors_origins: str = "http://localhost:3000"
    gemini_api_key: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_gemini_key(self) -> bool:
        key = (self.gemini_api_key or "").strip()
        return bool(key) and key != GEMINI_KEY_PLACEHOLDER


def settings_errors(settings: Settings) -> list[str]:
    """Config problems that stop the API from starting."""
    errors = []
    if not settings.has_gemini_key:
        errors.append(
            "GEMINI_API_KEY is missing or still the .env.example placeholder. "
            "Set it in api/.env (get one at https://aistudio.google.com/apikey)."
        )
    return errors


@lru_cache
def get_settings() -> Settings:
    return Settings()
