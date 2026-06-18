from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    server_name: str = "Product & Order MCP"
    server_version: str = "0.1.0"

    transport: str = "http"
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"

    catalog_api_base_url: str = "https://dummyjson.com"

    auth_enabled: bool = False

    cors_allow_origins: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
