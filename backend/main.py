"""
Главный модуль FastAPI-приложения.
Мониторинг конкурентов — MVP ассистент.
"""
import asyncio
import base64
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from backend.config import settings
from backend.models.schemas import (
    TextAnalysisRequest,
    ParseDemoRequest,
    TextAnalysisResponse,
    ImageAnalysisResponse,
    ParseDemoResponse,
    ParsedContent,
    HistoryResponse,
    CompetitorParsedResult,
    ParseCompetitorsResponse,
)
from backend.services import openai_service, parser_service, history_service


app = FastAPI(
    title="Competitor Monitor Assistant",
    description="Мультимодальный ассистент мониторинга конкурентов.",
    version="0.1.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


static_dir = Path(__file__).resolve().parent.parent / "frontend"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    """Главная страница (если есть index.html во frontend/templates)."""
    templates_dir = static_dir / "templates"
    index_path = templates_dir / "index.html"
    if index_path.exists():
        return HTMLResponse(index_path.read_text(encoding="utf-8"))
    return HTMLResponse(
        "<h1>Competitor Monitor Assistant</h1>"
        "<p>Используйте /docs для работы с API.</p>"
    )


@app.get("/health")
async def health() -> dict:
    """Проверка работоспособности сервиса."""
    return {"status": "ok"}


@app.post("/analyze_text", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest) -> TextAnalysisResponse:
    """Анализ текста конкурента."""
    try:
        analysis = await openai_service.analyze_text(request.text)
        history_service.add_entry(
            request_type="text",
            request_summary=request.text[:200],
            response_summary=analysis.summary or "Анализ текста конкурента",
        )
        return TextAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/analyze_image", response_model=ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)) -> ImageAnalysisResponse:
    """Анализ изображения конкурента."""
    try:
        content = await file.read()
        image_base64 = base64.b64encode(content).decode("utf-8")
        analysis = await openai_service.analyze_image(
            image_base64,
            mime_type=file.content_type or "image/jpeg",
        )
        history_service.add_entry(
            request_type="image",
            request_summary=file.filename or "image",
            response_summary=analysis.description or "Анализ изображения конкурента",
        )
        return ImageAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/parse_demo", response_model=ParseDemoResponse)
async def parse_demo(request: ParseDemoRequest) -> ParseDemoResponse:
    """Парсинг страницы конкурента (HTTP) и анализ контента."""
    title, h1, first_paragraph, error = await parser_service.parse_url(request.url)
    if error:
        data = ParsedContent(
            url=request.url,
            title=title,
            h1=h1,
            first_paragraph=None,
            error=error,
        )
        return ParseDemoResponse(success=False, data=data, error=error)

    analysis = await openai_service.analyze_parsed_content(title, h1, first_paragraph)
    parsed = ParsedContent(
        url=request.url,
        title=title,
        h1=h1,
        first_paragraph=first_paragraph,
        analysis=analysis,
    )

    history_service.add_entry(
        request_type="parse",
        request_summary=request.url,
        response_summary=analysis.summary or "Анализ распарсенного контента",
    )

    return ParseDemoResponse(success=True, data=parsed)


@app.post("/parsedemo", response_model=ParseCompetitorsResponse)
async def parse_competitors_demo() -> ParseCompetitorsResponse:
    """
    Демо-эндпоинт Selenium-парсинга конкурентов.

    Парсит все URL из настроек (config.competitor_urls), формирует сравнительный
    анализ через OpenAI и сохраняет результат в историю.
    """
    results_raw = await asyncio.to_thread(parser_service.parse_competitors)
    items: list[CompetitorParsedResult] = []
    for r in results_raw:
        item = CompetitorParsedResult(
            url=r.get("url", ""),
            title=r.get("title"),
            h1=r.get("h1"),
            first_paragraph=r.get("first_paragraph"),
            error=r.get("error"),
        )
        items.append(item)

    comparative_analysis = ""
    if items:
        comparative_analysis = await openai_service.analyze_competitors_comparison(results_raw)
        history_service.add_entry(
            request_type="parse",
            request_summary="Парсинг конкурентов (Selenium), " + str(len(items)) + " сайтов",
            response_summary=(comparative_analysis[:500] + "…") if len(comparative_analysis) > 500 else comparative_analysis or "Сравнительный анализ выполнен.",
        )

    return ParseCompetitorsResponse(
        success=bool(items),
        items=items,
        comparative_analysis=comparative_analysis or None,
    )


@app.get("/history", response_model=HistoryResponse)
async def get_history() -> HistoryResponse:
    """Получить последние записи истории."""
    items = history_service.get_history()
    return HistoryResponse(items=items, total=len(items))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )

