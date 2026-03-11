"""
Pydantic-схемы для API ассистента мониторинга конкурентов.
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


# === Запросы ===


class TextAnalysisRequest(BaseModel):
    """Запрос на анализ текста конкурента."""

    text: str = Field(..., min_length=10, description="Текст для анализа")


class ParseDemoRequest(BaseModel):
    """Запрос на парсинг URL."""

    url: str = Field(..., description="URL для парсинга")


# === Ответы ===


class CompetitorAnalysis(BaseModel):
    """Структурированный анализ конкурента."""

    strengths: List[str] = Field(default_factory=list, description="Сильные стороны")
    weaknesses: List[str] = Field(default_factory=list, description="Слабые стороны")
    unique_offers: List[str] = Field(
        default_factory=list, description="Уникальные предложения"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Рекомендации"
    )
    summary: str = Field("", description="Общее резюме")
    tariff_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=10,
        description="Оценка тарифной/ценовой политики конкурента (0-10)",
    )


class ImageAnalysis(BaseModel):
    """Анализ изображения конкурента."""

    description: str = Field("", description="Описание изображения")
    marketing_insights: List[str] = Field(
        default_factory=list, description="Маркетинговые инсайты"
    )
    visual_style_score: int = Field(
        0, ge=0, le=10, description="Оценка визуального стиля (0-10)"
    )
    visual_style_analysis: str = Field(
        "", description="Анализ визуального стиля конкурента"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Рекомендации"
    )
    design_score: int = Field(
        0,
        ge=0,
        le=10,
        description="Общая оценка визуального дизайна конкурента (0-10)",
    )
    tariff_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=10,
        description="Оценка ценового позиционирования по визуальным сигналам (0-10)",
    )


class ParsedContent(BaseModel):
    """Результат парсинга страницы."""

    url: str
    title: Optional[str] = None
    h1: Optional[str] = None
    first_paragraph: Optional[str] = None
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class TextAnalysisResponse(BaseModel):
    """Ответ на анализ текста."""

    success: bool
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class ImageAnalysisResponse(BaseModel):
    """Ответ на анализ изображения."""

    success: bool
    analysis: Optional[ImageAnalysis] = None
    error: Optional[str] = None


class ParseDemoResponse(BaseModel):
    """Ответ на парсинг и анализ."""

    success: bool
    data: Optional[ParsedContent] = None
    error: Optional[str] = None


# === История ===


class HistoryItem(BaseModel):
    """Элемент истории запросов."""

    id: str
    timestamp: datetime
    request_type: str  # "text", "image", "parse"
    request_summary: str
    response_summary: str


class HistoryResponse(BaseModel):
    """Ответ со списком истории."""

    items: List[HistoryItem]
    total: int


# === Selenium-парсинг конкурентов ===


class CompetitorParsedResult(BaseModel):
    """Результат Selenium-парсинга сайта конкурента."""

    url: str
    title: Optional[str] = None
    h1: Optional[str] = None
    first_paragraph: Optional[str] = None
    error: Optional[str] = None


class ParseCompetitorsResponse(BaseModel):
    """Ответ на /parsedemo с результатами парсинга конкурентов."""

    success: bool
    items: List[CompetitorParsedResult]
    comparative_analysis: Optional[str] = None

