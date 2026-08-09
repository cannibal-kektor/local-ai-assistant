# Локальный ИИ-ассистент

ИИ-ассистент, взаимодействующий с локальным сервером [Ollama](https://ollama.com)
через его OpenAI-совместимый HTTP API.

## Требования

- Ollama должна быть запущена (`ollama serve` или desktop-приложение Ollama).
- Скачайте модель:

  ```bash
  ollama pull qwen3:0.6b
  ```

## Структура проекта

```text
local-ai-assistant/
├── README.md
├── backend/
│   ├── pyproject.toml
│   └── src/
│       └── local_ai_assistant/
│           ├── application/       # ChatService и сценарии использования
│           ├── domain/            # Conversation, Message
│           ├── infrastructure/    # Psycopg, явный SQL, Ollama-клиент, сборка инфраструктуры
│           ├── ports/             # ConversationRepository, LLMClient
│           ├── presentation/
│           │   ├── console.py     # консольный интерфейс
│           │   └── api/           # FastAPI: схемы, роуты, обработчики ошибок
│           ├── composition.py     # сборка ChatService из Settings
│           ├── web_app.py         # фабрика FastAPI-приложения
│           └── __main__.py        # точка входа консольного приложения
└── web/                # браузерный фронтенд: HTML, CSS, vanilla JS 
    ├── index.html
    ├── styles.css
    └── app.js
```

## Установка

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e backend
```
## Настройка

История диалогов сохраняется в PostgreSQL. Необходим доступный сервер PostgreSQL.
Перед запуском приложения задайте `DATABASE_URL`:

```bash
export DATABASE_URL="postgresql://tzuser:<PASSWORD>@localhost:5432/tzdb"
```

Недостающие таблицы и индексы создаются автоматически при запуске приложения.

## Запуск консольного интерфейса

```bash
source .venv/bin/activate
local-ai-assistant
```
или
```bash
source .venv/bin/activate
python -m local_ai_assistant
```

## Запуск браузерного интерфейса

Браузерный интерфейс запускается как FastAPI-приложение через Uvicorn

```bash
.venv/bin/python -m uvicorn local_ai_assistant.web_app:create_app \
  --factory \
  --host 127.0.0.1 \
  --port 8000
```
