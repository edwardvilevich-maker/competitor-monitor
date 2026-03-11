"""
Конфигурация приложения и базовые настройки.
"""
import os
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings
from dotenv import load_dotenv


load_dotenv()


class Settings(BaseSettings):
    """Настройки приложения."""

    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_vision_model: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # История
    history_file: str = "history.json"
    max_history_items: int = 10

    # Парсер (HTTP и Selenium)
    parser_timeout: int = 10
    parser_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    )
    selenium_headless: bool = True
    # Список URL для Selenium «Парсинг конкурентов». Переопределить в .env: COMPETITOR_URLS=https://a.com,https://b.com
    competitor_urls: List[str] = [
        "https://moskva.mts.ru/personal/mobilnaya-svyaz/tarifi/vse-tarifi/mobile",
        "https://moskva.beeline.ru/customers/products/toptariffs/",
        "https://moscow.megafon.ru/marketplace/",
        "https://msk.t2.ru/tariffs",
    ]

    @field_validator("competitor_urls", mode="before")
    @classmethod
    def parse_competitor_urls(cls, v):
        if isinstance(v, str):
            return [u.strip() for u in v.split(",") if u.strip()]
        if v is None:
            return None  # чтобы сработал default
        return v or []

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

