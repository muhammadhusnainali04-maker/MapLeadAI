from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "MapLead AI"
    app_version: str = "0.2.0"
    environment: str = "development"
    # SQLite file inside backend/ by default. Set DATABASE_URL to use another location.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'maplead.db').as_posix()}"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Authentication
    secret_key: str | None = None
    access_token_hours: int = 12
    allow_registration: bool = True
    cookie_secure: bool = False  # set true when served over HTTPS
    rate_limit_enabled: bool = True

    # Data providers
    google_places_api_key: str | None = None
    outscraper_api_key: str | None = None
    serpapi_api_key: str | None = None
    # AI
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"

    @model_validator(mode="after")
    def _production_rules(self):
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS must list explicit origins, not *.")
        if self.environment == "production" and not (self.secret_key and self.cookie_secure):
            raise ValueError("In production, set SECRET_KEY and COOKIE_SECURE=true.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
