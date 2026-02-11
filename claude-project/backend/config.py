"""
Backend Configuration
환경 변수 및 설정 관리
"""
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """애플리케이션 설정"""

    # API 설정
    app_name: str = "Elder Care API"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./elder_care.db"  # SQLite for MVP

    # LLM (Upstage Solar)
    upstage_api_key: str
    upstage_model: str = "solar-pro"
    upstage_base_url: str = "https://api.upstage.ai/v1/solar"

    # STT Service
    stt_provider: str = "whisper"  # or "upstage", "google", etc.
    openai_api_key: str = ""  # for Whisper

    # RAG / Search
    tavily_api_key: str

    # Storage
    upload_dir: str = "./uploads"
    max_file_size: int = 100 * 1024 * 1024  # 100MB

    # FCM (Firebase Cloud Messaging)
    fcm_credentials_path: str = "./fcm-credentials.json"

    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )


@lru_cache()
def get_settings() -> Settings:
    """설정 싱글톤"""
    return Settings()
