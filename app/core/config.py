from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "local"
    app_name: str = "alumni-connect"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "replace-me"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/alumni_connect"
    redis_url: str = "redis://localhost:6379/0"
    default_institute_timezone: str = "Asia/Kolkata"
    location_default_ttl_hours: int = 24
    location_max_ttl_hours: int = 168
    whatsapp_provider: str = "fake"
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_groups_enabled: bool = False
    routing_provider: str = "fake"
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_api_version: str = "v22.0"
    whatsapp_oba_confirmed: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
