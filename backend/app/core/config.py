"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "Backlog API"
    environment: str = "development"
    debug: bool = True

    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: str

    # Database
    database_url: str

    # AI Provider (Adaption)
    adaption_api_key: str
    adaption_base_url: str = "https://api.adaption.ai"
    adaption_model: str = "adaption-1"

    # NVIDIA AI Provider (backup)
    nvidia_api_key: str
    nvidia_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"

    # CORS - stored as comma-separated string in .env, parsed to list
    cors_origins_str: str = "http://localhost:3000,https://backlog-tawny.vercel.app"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.cors_origins_str.split(",") if o.strip()]

    # CORS regex - covers Vercel preview deployments (backlog-git-*.vercel.app)
    cors_origin_regex: str = r"^https://backlog(-[a-z0-9-]+)?\.vercel\.app$"

    # Worker
    worker_poll_interval: int = 5
    worker_max_retries: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()