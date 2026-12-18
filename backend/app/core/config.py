from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "QueryCraft"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Primary metadata database
    database_url: str = "sqlite:///./querycraft.db"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Security & JWT
    secret_key: str = Field(default="dev-only-change-in-production-32-byte-secret-key")
    encryption_key: str = Field(default="")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # CORS & Rate Limiting
    cors_origins: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    rate_limit_requests_per_minute: int = 120

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # AI Providers
    default_ai_provider: str = "fallback"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # SQL Security & Execution Limits
    sql_max_rows: int = 1000
    sql_timeout_seconds: int = 15
    sql_max_joins: int = 6
    sql_max_subquery_depth: int = 3
    query_cache_ttl_seconds: int = 300

    # File storage
    upload_dir: str = "./data/uploads"
    max_upload_size_mb: int = 50


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
