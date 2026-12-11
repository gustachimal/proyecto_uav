from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _split_csv(value: str | None) -> list[str]:
    if value is None:
        return []
    return [item.strip() for item in str(value).split(",") if item.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "UAV Python API"
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 5000

    # Se guardan como CSV para que .env sea simple: FRONTEND_ORIGINS=a,b,c
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    strict_origin_check: bool = True
    allowed_hosts: str = "localhost,127.0.0.1,0.0.0.0"

    secret_key: str = "change-me"
    access_token: str = ""
    token_expire_seconds: int = 3600

    default_admin_username: str | None = "admin"
    default_admin_password: str | None = None

    database_path: str = "./data/uav_datastack.db"

    

    telemetry_provider: str = "simulated"
    connection_string: str = "tcp:127.0.0.1:5762" # <-- Agrega esta línea
    telemetry_interval_seconds: float = 0.5
    telemetry_interval_seconds: float = 0.5
    start_lat: float = 19.8221
    start_lon: float = -99.2473

    video_source: str | None = None

    @field_validator("video_source", mode="before")
    @classmethod
    def empty_video_source_to_none(cls, value):
        if value is None:
            return None
        value = str(value).strip()
        return value or None

    @property
    def frontend_origin_list(self) -> list[str]:
        return _split_csv(self.frontend_origins)

    @property
    def allowed_host_list(self) -> list[str]:
        return _split_csv(self.allowed_hosts)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
