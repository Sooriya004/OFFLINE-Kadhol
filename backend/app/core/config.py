from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "OFFLINE"
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'offline.db').as_posix()}"

    JWT_SECRET: str = "offline-dev-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "profile-photos"

    LLM_PROVIDER: str = "auto"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    DAILY_NOTE_LIMIT: int = 8
    MAX_CHAT_SLOTS_DEFAULT: int = 3
    AI_MATCH_COOLDOWN_DAYS: int = 7

    PLACES_PROVIDER: str = "auto"
    GOOGLE_MAPS_API_KEY: str = ""

    MAX_UPLOAD_SIZE_MB: int = 5
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    SEED_ASSETS_DIR: Path = BASE_DIR / "seed_assets"

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url and "+asyncpg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.sqlalchemy_database_url.startswith("sqlite")

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [item.strip().rstrip("/") for item in self.CORS_ORIGINS.split(",") if item.strip()]
        fe = self.FRONTEND_URL.strip().rstrip("/")
        if fe and fe not in origins:
            origins.append(fe)
        return origins

    @property
    def is_supabase_storage_configured(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_SERVICE_ROLE_KEY)

    @property
    def active_places_provider(self) -> str:
        if self.PLACES_PROVIDER == "google" and self.GOOGLE_MAPS_API_KEY:
            return "google_places"
        if self.PLACES_PROVIDER == "auto" and self.GOOGLE_MAPS_API_KEY:
            return "google_places"
        if self.PLACES_PROVIDER == "osm":
            return "openstreetmap"
        return "demo_curated"

    @property
    def active_llm_provider(self) -> str:
        if self.LLM_PROVIDER == "gemini" and self.GEMINI_API_KEY:
            return "gemini"
        if self.LLM_PROVIDER == "openai" and self.OPENAI_API_KEY:
            return "openai"
        if self.LLM_PROVIDER == "auto":
            if self.GEMINI_API_KEY:
                return "gemini"
            if self.OPENAI_API_KEY:
                return "openai"
        return "demo_rule_based"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.SEED_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    return settings
