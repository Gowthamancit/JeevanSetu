"""
JeevanSetu – Application Settings (Phase 1)
Loads configuration from environment variables with type validation.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── App ───────────────────────────────────────────────────
    app_title: str = Field(default="JeevanSetu Health API")
    app_version: str = Field(default="1.0.0")
    app_env: str = Field(default="development")
    app_debug: bool = Field(default=False)
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)

    # ── PostgreSQL ────────────────────────────────────────────
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = Field(default="postgres")
    postgres_port: int = Field(default=5432)

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ── MongoDB ───────────────────────────────────────────────
    mongo_user: str
    mongo_password: str
    mongo_db: str
    mongo_host: str = Field(default="mongodb")
    mongo_port: int = Field(default=27017)

    @property
    def mongo_uri(self) -> str:
        return (
            f"mongodb://{self.mongo_user}:{self.mongo_password}"
            f"@{self.mongo_host}:{self.mongo_port}/{self.mongo_db}"
            f"?authSource=admin"
        )

    # ── JWT ───────────────────────────────────────────────────
    jwt_secret_key: str
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=60)
    jwt_refresh_token_expire_days: int = Field(default=7)

    # ── AES-256 Encryption ────────────────────────────────────
    aes_encryption_key: str  # Must be exactly 32 chars


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
