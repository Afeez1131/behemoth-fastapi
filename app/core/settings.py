# type: ignore
import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """The settings for the application."""

    model_config = SettingsConfigDict(env_file=".env")

    # App
    DEBUG: bool = os.environ.get("DEBUG", False)
    BASE_URL: str = os.environ.get("BASE_URL", "http://localhost:3000")
    PORT: int = os.environ.get("PORT", 3000)

    # Logfire
    LOGFIRE_TOKEN: str | None = os.environ.get("LOGFIRE_TOKEN")

    # DB Settings
    DB_HOST: str = os.environ.get("DB_HOST", "localhost")
    DB_PORT: int = os.environ.get("DB_PORT", 5432)
    DB_USER: str = os.environ.get("DB_USER", "postgres")
    DB_PASSWORD: str = os.environ.get("DB_PASSWORD", "password")
    DB_NAME: str = os.environ.get("DB_NAME", "behemoth")

    USE_SQL: bool = os.environ.get("USE_SQL", "false").lower() == "true"
    USE_PSQL: bool = os.environ.get("USE_PSQL", "false").lower() == "true"

    if USE_SQL and USE_PSQL:
        raise RuntimeError("You cannot use SQL and PSQL")

    if USE_SQL:
        DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./events.db")
    else:
        DATABASE_URL: str = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    POSTGRES_DATABASE_URL: str = os.environ.get("POSTGRES_DATABASE_URL")


    # REDIS
    REDIS_BROKER_URL: str = os.environ.get("REDIS_BROKER_URL")

    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-this")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))


    REQ_RATE: int = int(os.getenv("REQ_RATE", 100))
    REQ_RATE_TIME: int = int(os.getenv("REQ_RATE_TIME", 3600))




@lru_cache
def get_settings():
    """This function returns the settings obj for the application."""
    return Settings()
