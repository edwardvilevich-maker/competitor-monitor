"""
Клиент API бэкенда «Мониторинг конкурентов».
"""
import base64
from typing import Any, Optional

import requests

DEFAULT_BASE_URL = "http://127.0.0.1:8000"


class ClientAPI:
    """Обёртка над HTTP-запросами к FastAPI-бэкенду."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: int = 60):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def analyze_text(self, text: str) -> dict[str, Any]:
        """POST /analyze_text — анализ текста конкурента."""
        r = requests.post(
            self._url("/analyze_text"),
            json={"text": text},
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()

    def analyze_image(self, image_path: str) -> dict[str, Any]:
        """POST /analyze_image — анализ изображения (файл по пути)."""
        with open(image_path, "rb") as f:
            data = f.read()
        b64 = base64.b64encode(data).decode("utf-8")
        # Backend ожидает multipart/form-data с полем file
        with open(image_path, "rb") as f:
            files = {"file": (image_path.split("/")[-1].split("\\")[-1], f)}
            r = requests.post(
                self._url("/analyze_image"),
                files=files,
                timeout=self.timeout,
            )
        r.raise_for_status()
        return r.json()

    def parse_demo(self, url: str) -> dict[str, Any]:
        """POST /parse_demo — парсинг страницы и анализ контента."""
        r = requests.post(
            self._url("/parse_demo"),
            json={"url": url},
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()

    def parsedemo(self) -> dict[str, Any]:
        """POST /parsedemo — Selenium-парсинг списка конкурентов из конфига."""
        # Долгий таймаут: 4 сайта + задержки + сравнительный анализ через OpenAI
        r = requests.post(self._url("/parsedemo"), timeout=600)
        r.raise_for_status()
        return r.json()

    def history(self) -> dict[str, Any]:
        """GET /history — последние записи истории."""
        r = requests.get(self._url("/history"), timeout=10)
        r.raise_for_status()
        return r.json()

    def health(self) -> dict[str, Any]:
        """GET /health — проверка доступности API."""
        r = requests.get(self._url("/health"), timeout=5)
        r.raise_for_status()
        return r.json()
