# Документация — Мониторинг конкурентов

## Структура проекта

```
PEn08/
├── backend/
│   ├── __init__.py
│   ├── config.py           # Настройки (OpenAI, API, история, парсер, competitor_urls)
│   ├── main.py             # FastAPI-приложение и эндпоинты
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py      # Pydantic: запросы/ответы, история
│   └── services/
│       ├── __init__.py
│       ├── openai_service.py   # Анализ текста/изображений/контента (OpenAI)
│       ├── parser_service.py   # HTTP-парсинг + Selenium по списку URL
│       └── history_service.py  # Запись/чтение history.json (до 10 записей)
├── frontend/
│   ├── templates/
│   │   └── index.html      # Мини-страница с формами и результатами
│   └── static/
│       ├── styles.css
│       └── app.js          # Вызовы /analyze_text, /analyze_image, /parse_demo, /history
├── desktop/
│   ├── client_api.py       # HTTP-клиент к API
│   ├── ui_main.py          # Окно PyQt6 (вкладки: текст, изображение, парсинг, история)
│   └── build.py            # Сборка competitionmonitor.exe (PyInstaller)
├── data/                   # Тестовые файлы для /analyze_text и /analyze_image
├── requirements.txt
├── .env                    # Не в git: OPENAI_API_KEY, OPENAI_MODEL, OPENAI_VISION_MODEL
├── history.json            # Создаётся автоматически, последние 10 запросов
├── README.md
└── docs.md
```

## API

Базовый URL: `http://localhost:8000` (или хост/порт из конфига).

### GET /health

Проверка доступности сервиса.

**Ответ:** `{"status": "ok"}`

---

### POST /analyze_text

Анализ текста конкурента. Тело запроса — JSON.

**Тело:**

```json
{
  "text": "Текст описания продукта или сайта конкурента (минимум 10 символов)..."
}
```

**Ответ (успех):**

```json
{
  "success": true,
  "analysis": {
    "strengths": ["сильная сторона 1", "..."],
    "weaknesses": ["слабая сторона 1", "..."],
    "unique_offers": ["уникальное предложение 1", "..."],
    "recommendations": ["рекомендация 1", "..."],
    "summary": "Краткое резюме",
    "tariff_score": 7
  },
  "error": null
}
```

`tariff_score` — число 0–10 или `null` (оценка тарифной/ценовой политики).

---

### POST /analyze_image

Анализ изображения (баннер, сайт, упаковка). Формат: `multipart/form-data`, поле `file` — файл изображения.

**Пример (curl):**

```bash
curl -X POST http://localhost:8000/analyze_image -F "file=@data/banner.png"
```

**Ответ (успех):**

```json
{
  "success": true,
  "analysis": {
    "description": "Описание изображения",
    "marketing_insights": ["инсайт 1", "..."],
    "visual_style_score": 7,
    "visual_style_analysis": "Анализ визуального стиля",
    "recommendations": ["рекомендация 1", "..."],
    "design_score": 8,
    "tariff_score": 6
  },
  "error": null
}
```

- `design_score` — общая оценка визуального дизайна (0–10).
- `tariff_score` — оценка ценового позиционирования по визуалу (0–10 или `null`).

---

### POST /parse_demo

Парсинг одной страницы по URL (HTTP + BeautifulSoup), затем анализ извлечённого контента (title, h1, первый абзац) через модель.

**Тело:**

```json
{
  "url": "https://example.com"
}
```

**Ответ (успех):**

```json
{
  "success": true,
  "data": {
    "url": "https://example.com",
    "title": "Example Domain",
    "h1": "Example Domain",
    "first_paragraph": "Текст первого абзаца...",
    "analysis": { "strengths": [...], "weaknesses": [...], "..." },
    "error": null
  },
  "error": null
}
```

При ошибке парсинга в `data` будет `error`, `success` может быть `false`.

---

### POST /parsedemo

Selenium-парсинг списка URL конкурентов из конфига (`backend/config.py`, параметр `competitor_urls`). Для каждого URL извлекаются title, h1, первый абзац; результаты сохраняются в историю.

**Тело:** пусто.

**Ответ:**

```json
{
  "success": true,
  "items": [
    {
      "url": "https://competitor1.com",
      "title": "...",
      "h1": "...",
      "first_paragraph": "...",
      "error": null
    }
  ]
}
```

---

### GET /history

Возврат последних записей истории (до 10).

**Ответ:**

```json
{
  "items": [
    {
      "id": "uuid",
      "timestamp": "2025-03-11T12:00:00",
      "request_type": "text",
      "request_summary": "первые 200 символов запроса",
      "response_summary": "первые 500 символов ответа"
    }
  ],
  "total": 1
}
```

## Мультимодальность

- **Текст:** один эндпоинт `POST /analyze_text` с полем `text` в JSON.
- **Изображения:** один эндпоинт `POST /analyze_image` с загрузкой файла в поле `file` (multipart). Поддерживаются форматы изображений, принимаемые OpenAI (JPEG, PNG, GIF, WebP). Ответ содержит текстовое описание, инсайты и числовые оценки (`visual_style_score`, `design_score`, `tariff_score`).

Оба типа запросов пишутся в общую историю и отображаются в веб-интерфейсе и десктоп-клиенте.

## История запросов

- Файл: `history.json` в корне проекта (путь настраивается в `backend/config.py`).
- При каждом успешном вызове `/analyze_text`, `/analyze_image`, `/parse_demo` и при вызове `/parsedemo` в историю добавляется запись; хранятся только последние `max_history_items` (по умолчанию 10). Старые записи удаляются.

## Примеры запросов (curl)

```bash
# Health
curl http://localhost:8000/health

# Анализ текста
curl -X POST http://localhost:8000/analyze_text \
  -H "Content-Type: application/json" \
  -d '{"text": "Наш тариф для малого бизнеса: 500 руб/мес, безлимитный трафик."}'

# Анализ изображения
curl -X POST http://localhost:8000/analyze_image -F "file=@data/sample.png"

# Парсинг страницы
curl -X POST http://localhost:8000/parse_demo \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# История
curl http://localhost:8000/history
```

Тестовые файлы из папки `data/` можно использовать как содержимое для `text` или как `file` для `/analyze_image`.
