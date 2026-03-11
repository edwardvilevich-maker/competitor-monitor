# Мониторинг конкурентов — MVP-ассистент

Мультимодальный ассистент для анализа конкурентов: текст, изображения (баннеры, сайты, упаковка) и сбор данных с веб-страниц.

## Возможности

- **Анализ текста** — сильные/слабые стороны, уникальные предложения, рекомендации, оценка тарифов (`tariff_score`).
- **Анализ изображений** — описание, маркетинговые инсайты, оценка визуального стиля и дизайна (`design_score`, `tariff_score`).
- **Парсинг страниц** — извлечение title, h1, первого абзаца по URL (HTTP) и анализ через модель; отдельно — Selenium-сбор по списку URL из конфига.
- **История** — последние 10 запросов в `history.json`.

## Требования

- Python 3.10+
- Файл `.env` с ключом OpenAI (см. ниже).

## Установка

```bash
git clone <URL репозитория>
cd PEn08
pip install -r requirements.txt
```

Создайте в корне проекта файл `.env`:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
```

Не добавляйте `.env` в репозиторий — он уже в `.gitignore`.

## Запуск

### Backend (FastAPI)

Из корня проекта:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Либо:

```bash
python -m backend.main
```

После запуска:

- Веб-интерфейс: http://localhost:8000/
- Документация API: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Десктоп-клиент (PyQt6)

Сначала запустите backend, затем:

```bash
python desktop/ui_main.py
```

### Сборка competitionmonitor.exe

```bash
python desktop/build.py
```

Исполняемый файл появится в `dist/competitionmonitor.exe`. Перед использованием убедитесь, что backend запущен на `http://127.0.0.1:8000`.

## Тестирование эндпоинтов

- Текст: файлы из папки `data/` можно отправить в теле запроса к `POST /analyze_text`.
- Изображения: загрузка файла на `POST /analyze_image` (multipart).
- Парсинг: `POST /parse_demo` с телом `{"url": "https://example.com"}`.
- Selenium-демо: `POST /parsedemo` (URL берутся из `backend/config.py`, список `competitor_urls`).

Подробнее — в [docs.md](docs.md).

## Структура проекта

- `backend/` — FastAPI, конфиг, схемы, сервисы (OpenAI, парсер, история).
- `frontend/` — мини-веб (templates, static).
- `desktop/` — клиент PyQt6 и скрипт сборки.
- `data/` — тестовые тексты и изображения.

## Безопасность

Не публикуйте в репозитории файл `.env` и API-ключи. Используйте `.env` только локально и добавьте его в `.gitignore`.
