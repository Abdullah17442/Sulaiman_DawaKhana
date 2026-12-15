"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    app_name: str = "covid-ai-chatbot-api"
    mongodb_uri: str | None = None
    mongodb_database: str = "covid_ai_chatbot"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.6-flash"
    gemini_timeout_ms: int = 20_000
    max_image_size_bytes: int = 10 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "covid-ai-chatbot-api"),
        mongodb_uri=os.getenv("MONGODB_URI"),
        mongodb_database=os.getenv("MONGODB_DATABASE", "covid_ai_chatbot"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.6-flash"),
        gemini_timeout_ms=int(os.getenv("GEMINI_TIMEOUT_MS", "20000")),
        max_image_size_bytes=int(
            os.getenv("MAX_IMAGE_SIZE_BYTES", str(10 * 1024 * 1024))
        ),
    )
