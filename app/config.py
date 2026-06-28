from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RelayBox"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://relaybox:relaybox@localhost:5432/relaybox"
    redis_url: str = "redis://localhost:6379/0"
    api_key: str = "dev-relaybox-key"
    webhook_secret: str = "dev-webhook-secret"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
