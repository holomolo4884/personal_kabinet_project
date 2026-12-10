from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

NewsMode = Literal["live", "cache", "snapshot"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LC_", extra="ignore")

    app_name: str = "Личный кабинет"
    version: str = "0.1.0"
    database_url: str = "sqlite+aiosqlite:///./data/app.db"
    news_mode: NewsMode = "live"
    default_timezone: str = "Europe/Moscow"
    cookie_secure: bool = False
    seed_demo: bool = False
    session_cookie: str = "lc_session"
    session_ttl_days: int = 365
    port: int = 8000


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
