"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

BACKEND_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


@dataclass(frozen=True)
class Settings:
    app_name: str = "covid-ai-chatbot-api"
    mongodb_uri: str | None = None
    mongodb_database: str = "covid_ai_chatbot"
    mongodb_server_selection_timeout_ms: int = 5_000
    cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )
    gemini_api_key: str | None = None
    google_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    gemini_timeout_ms: int = 20_000
    max_image_size_bytes: int = 10 * 1024 * 1024
    max_document_size_bytes: int = 15 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    load_dotenv(dotenv_path=BACKEND_ENV_FILE, override=False)
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if api_key:
        os.environ["GOOGLE_API_KEY"] = api_key
    cors_origins = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    )
    if "*" in cors_origins:
        raise ValueError("CORS_ORIGINS must list explicit origins, not '*'.")
    for origin in cors_origins:
        parsed_origin = urlsplit(origin)
        if (
            parsed_origin.scheme not in {"http", "https"}
            or not parsed_origin.netloc
            or parsed_origin.path not in {"", "/"}
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise ValueError(f"Invalid CORS origin: {origin}")
    mongodb_timeout_ms = int(
        os.getenv("MONGODB_SERVER_SELECTION_TIMEOUT_MS", "5000")
    )
    gemini_timeout_ms = int(os.getenv("GEMINI_TIMEOUT_MS", "20000"))
    if mongodb_timeout_ms <= 0:
        raise ValueError("MONGODB_SERVER_SELECTION_TIMEOUT_MS must be positive.")
    if gemini_timeout_ms <= 0:
        raise ValueError("GEMINI_TIMEOUT_MS must be positive.")
    return Settings(
        app_name=os.getenv("APP_NAME", "covid-ai-chatbot-api"),
        mongodb_uri=os.getenv("MONGODB_URI"),
        mongodb_database=os.getenv("MONGODB_DATABASE", "covid_ai_chatbot"),
        mongodb_server_selection_timeout_ms=mongodb_timeout_ms,
        cors_origins=cors_origins,
        gemini_api_key=api_key,
        google_api_key=api_key,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        gemini_timeout_ms=gemini_timeout_ms,
        max_image_size_bytes=int(
            os.getenv("MAX_IMAGE_SIZE_BYTES", str(10 * 1024 * 1024))
        ),
        max_document_size_bytes=int(
            os.getenv("MAX_DOCUMENT_SIZE_BYTES", str(15 * 1024 * 1024))
        ),
    )
