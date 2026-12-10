"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
from functools import lru_cache
import os


@dataclass(frozen=True)
class Settings:
    app_name: str = "covid-ai-chatbot-api"
    mongodb_uri: str | None = None
    mongodb_database: str = "covid_ai_chatbot"
    gemini_api_key: str | None = None
    max_image_size_bytes: int = 10 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "covid-ai-chatbot-api"),
        mongodb_uri=os.getenv("MONGODB_URI"),
        mongodb_database=os.getenv("MONGODB_DATABASE", "covid_ai_chatbot"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        max_image_size_bytes=int(
            os.getenv("MAX_IMAGE_SIZE_BYTES", str(10 * 1024 * 1024))
        ),
    )
