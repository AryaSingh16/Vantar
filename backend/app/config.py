from __future__ import annotations

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://fusion:fusion@localhost:5432/fusionbridge"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 30
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    ML_MODEL_PATH: str = "./models"
    SYNTHETIC_SEED: int = 42
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173,https://localhost,http://localhost"
    API_PORT: int = 8000
    API_HOST: str = "0.0.0.0"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

@lru_cache()
def get_settings() -> Settings:
    """Returns a cached instance of the application settings."""
    return Settings()
