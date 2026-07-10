"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-based settings for the API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "trace"
    app_debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    secret_key: str = "change-me"
    archive_root: str = "./data/archive"
    max_upload_size_mb: int = 100

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "trace_research"
    postgres_user: str = "trace"
    postgres_password: str = "trace_dev_password"
    database_url: str | None = None
    opensearch_url: str = "http://localhost:9200"
    opensearch_index_documents: str = "trace_documents"
    opensearch_enabled: bool = True

    @property
    def async_database_url(self) -> str:
        """Async SQLAlchemy URL for FastAPI runtime."""
        if self.database_url:
            url = self.database_url
            if url.startswith("postgresql://"):
                return url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        """Sync SQLAlchemy URL for Alembic migrations."""
        if self.database_url:
            url = self.database_url
            if "+asyncpg" in url:
                return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
            if url.startswith("postgresql://"):
                return url.replace("postgresql://", "postgresql+psycopg2://", 1)
            return url
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
