"""
Сервис для работы с OpenAI API.
"""
import base64
import json
import re
from typing import Any, List, Optional

from openai import OpenAI

from backend.config import settings
from backend.models.schemas import CompetitorAnalysis, ImageAnalysis


class OpenAIService:
    """Сервис для анализа через OpenAI."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.vision_model = settings.openai_vision_model

    def _parse_json_response(self, content: str) -> dict:
        """Извлечь JSON из ответа модели."""
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
        if json_match:
            content = json_match.group(1)

        json_match = re.search(r"\{[\s\S]*\}", content)
        if json_match:
            content = json_match.group(0)

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {}

    async def analyze_text(self, text: str) -> CompetitorAnalysis:
        """Анализ текста конкурента."""
        system_prompt = """Ты — эксперт по конкурентному анализу. Проанализируй предоставленный текст конкурента и верни структурированный JSON-ответ.

Формат ответа (строго JSON):
{
    "strengths": ["сильная сторона 1", "сильная сторона 2", ...],
    "weaknesses": ["слабая сторона 1", "слабая сторона 2", ...],
    "unique_offers": ["уникальное предложение 1", "уникальное предложение 2", ...],
    "recommendations": ["рекомендация 1", "рекомендация 2", ...],
    "summary": "Краткое резюме анализа",
    "tariff_score": 0
}

Важно:
- Каждый массив должен содержать 3-5 пунктов
- Пиши на русском языке
- Будь конкретен и практичен в рекомендациях"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Проанализируй текст конкурента:\n\n{text}",
                },
            ],
            temperature=0.7,
            max_tokens=2000,
        )

        content = response.choices[0].message.content
        data = self._parse_json_response(content)

        return CompetitorAnalysis(
            strengths=data.get("strengths", []),
            weaknesses=data.get("weaknesses", []),
            unique_offers=data.get("unique_offers", []),
            recommendations=data.get("recommendations", []),
            summary=data.get("summary", ""),
             tariff_score=data.get("tariff_score"),
        )

    async def analyze_image(
        self,
        image_base64: str,
        mime_type: str = "image/jpeg",
    ) -> ImageAnalysis:
        """Анализ изображения (баннер, сайт, упаковка)."""
        system_prompt = """Ты — эксперт по визуальному маркетингу и дизайну. Проанализируй изображение конкурента (баннер, сайт, упаковка товара и т.д.) и верни структурированный JSON-ответ.

Формат ответа (строго JSON):
{
    "description": "Детальное описание того, что изображено",
    "marketing_insights": ["инсайт 1", "инсайт 2", ...],
    "visual_style_score": 7,
    "visual_style_analysis": "Анализ визуального стиля конкурента",
    "recommendations": ["рекомендация 1", "рекомендация 2", ...],
    "design_score": 0,
    "tariff_score": 0
}

Важно:
- visual_style_score от 0 до 10
- Каждый массив должен содержать 3-5 пунктов
- Пиши на русском языке
- Оценивай: цветовую палитру, типографику, композицию, UX/UI элементы"""

        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Проанализируй это изображение конкурента с точки зрения маркетинга и дизайна:",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_base64}",
                            },
                        },
                    ],
                },
            ],
            temperature=0.7,
            max_tokens=2000,
        )

        content = response.choices[0].message.content
        data = self._parse_json_response(content)

        return ImageAnalysis(
            description=data.get("description", ""),
            marketing_insights=data.get("marketing_insights", []),
            visual_style_score=data.get("visual_style_score", 5),
            visual_style_analysis=data.get("visual_style_analysis", ""),
            recommendations=data.get("recommendations", []),
            design_score=data.get("design_score", 0),
            tariff_score=data.get("tariff_score"),
        )

    async def analyze_parsed_content(
        self,
        title: Optional[str],
        h1: Optional[str],
        paragraph: Optional[str],
    ) -> CompetitorAnalysis:
        """Анализ распарсенного контента сайта."""
        content_parts = []
        if title:
            content_parts.append(f"Заголовок страницы (title): {title}")
        if h1:
            content_parts.append(f"Главный заголовок (H1): {h1}")
        if paragraph:
            content_parts.append(f"Первый абзац: {paragraph}")

        combined_text = "\n\n".join(content_parts)

        if not combined_text.strip():
            return CompetitorAnalysis(summary="Не удалось извлечь контент для анализа")

        return await self.analyze_text(combined_text)

    async def analyze_competitors_comparison(self, items: List[dict[str, Any]]) -> str:
        """
        Сравнительный анализ нескольких конкурентов по распарсенным данным.
        Возвращает текст сравнительного анализа на русском.
        """
        if not items or not settings.openai_api_key:
            return ""
        parts = []
        for i, row in enumerate(items, 1):
            url = row.get("url", "")
            title = row.get("title") or "—"
            h1 = row.get("h1") or "—"
            para = (row.get("first_paragraph") or "—")[:400]
            err = row.get("error")
            parts.append(
                f"Конкурент {i} ({url}):\nTitle: {title}\nH1: {h1}\nФрагмент: {para}"
                + (f"\nОшибка парсинга: {err}" if err else "")
            )
        text = "\n\n---\n\n".join(parts)
        prompt = (
            "Ниже приведены данные с сайтов нескольких телеком-конкурентов (тарифы/услуги). "
            "Дай сравнительный анализ: общие черты, отличия, сильные и слабые стороны каждого, "
            "рекомендации по позиционированию. Пиши структурированно, на русском языке."
        )
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Ты — эксперт по конкурентному анализу телеком-рынка. Отвечай развёрнуто, только текстом."},
                    {"role": "user", "content": f"{prompt}\n\n{text}"},
                ],
                temperature=0.5,
                max_tokens=2000,
            )
            return (response.choices[0].message.content or "").strip()
        except Exception:
            return ""

openai_service = OpenAIService()

