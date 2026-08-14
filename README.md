# Локальный ИИ-ассистент

ИИ-ассистент, взаимодействующий с локальным сервером [Ollama](https://ollama.com)
через его OpenAI-совместимый HTTP API.

Приложение поддерживает несколько пользователей: каждый пользователь входит по
имени и паролю и видит только свои собственные диалоги.

## Требования

- Ollama должна быть запущена (`ollama serve` или desktop-приложение Ollama).
- Скачайте модель генерации ответов и модель эмбеддингов:

  ```bash
  ollama pull qwen3:0.6b
  ollama pull qwen3-embedding:0.6b
  ```

## Структура проекта

```text
local-ai-assistant/
├── README.md
├── backend/
│   ├── pyproject.toml
│   └── src/
│       └── local_ai_assistant/
│           ├── application/       # ChatService, AuthService, TokenQuotaService, RetrievalService,
│           │                     # DocumentIngestionService, text_document_parser, text_chunker,
│           │                     # ToolCallingAgent
│           ├── domain/            # Conversation, Message, User, TokenUsage, RetrievedChunk,
│           │                     # PreparedChunk, IngestedDocument
│           ├── infrastructure/    # Psycopg, явный SQL, Ollama-клиенты (чат и эмбеддинги), pgvector,
│           │                     # bcrypt, tools/ (SQLReadTool, FileReadTool, TokenCountTool)
│           ├── ports/             # ConversationRepository, UserRepository, TokenUsageRepository,
│           │                     # PasswordHasher, LLMClient, EmbeddingClient, DocumentRepository,
│           │                     # Tool
│           ├── presentation/
│           │   ├── console.py     # консольный интерфейс
│           │   └── api/           # FastAPI: схемы, роуты, обработчики ошибок
│           ├── composition.py     # сборка сервисов приложения из Settings
│           ├── web_app.py         # фабрика FastAPI-приложения
│           └── __main__.py        # точка входа консольного приложения
└── web/                # браузерный фронтенд: HTML, CSS, vanilla JS
    ├── index.html
    ├── login.html
    ├── styles.css
    ├── app.js          # исходник
    ├── app.bundle.js   # сгенерированный `npm run build` браузерный бандл
    ├── login.js
    ├── package.json
    └── package-lock.json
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


Вход в браузерный интерфейс — по имени пользователя и паролю
(`POST /api/auth/login`), сессия хранится в подписанной cookie (без JWT).
Для подписи cookie обязательна переменная окружения `SESSION_SECRET`:

```bash
export SESSION_SECRET="<случайная строка>"
```

### Часовая квота токенов

У каждого пользователя есть независимый часовой лимит токенов, общий для
браузерного и консольного интерфейсов. Лимит задаётся переменной окружения
`TOKEN_LIMIT_PER_HOUR` (целое число больше нуля):

```bash
export TOKEN_LIMIT_PER_HOUR=10000
```


### Переменные окружения RAG

```bash
export OLLAMA_EMBEDDING_MODEL="qwen3-embedding:0.6b"  # модель эмбеддингов
export EMBEDDING_DIMENSION=1024  # размерность вектора этой модели (целое число > 0)
export RAG_TOP_K=3          # максимум фрагментов, добавляемых в контекст LLM (целое число > 0)
export RAG_MIN_SIMILARITY=0.35  # минимальное косинусное сходство фрагмента с вопросом, диапазон [-1, 1]
```

### Загрузка документов в RAG базу знаний

Авторизованный пользователь может загрузить `.txt` файл через браузерный интерфейс
(кнопка «Загрузить документ» в боковой панели, `POST /api/documents/upload`).
Загруженный файл проходит конвейер:

```text
.txt → UTF-8 парсер → чанкинг (RecursiveCharacterTextSplitter) с перекрытием
     → эмбеддинг qwen3-embedding → атомарная запись в documents/document_chunks
```

Настройки загрузки:

```bash
export DOCUMENT_MAX_SIZE_BYTES=1048576  # максимальный размер файла в байтах
export DOCUMENT_CHUNK_SIZE=1200         # максимальный размер фрагмента в символах
export DOCUMENT_CHUNK_OVERLAP=200       # перекрытие между соседними фрагментами в символах
```

### Агент с инструментами

RAG (см. выше) по-прежнему выполняется отдельно и добавляет контекст базы знаний до
запуска агента — в инструмент он не превращён.

Доступные инструменты:

```text
SQLRead     — один read-only SQL-запрос к БД приложения (можно изучить схему через
              information_schema.tables/columns)
FileRead    — чтение .txt файла из каталога FILE_READ_ROOT
TokenCount  — подсчёт токенов настроенного токенизатора в переданном тексте
```

Настройки:

```bash
export FILE_READ_ROOT="/root/tz/tool-files"          # обязательна, каталог должен существовать

export AGENT_MAX_STEPS=5                    # предел шагов цикла «модель → инструмент» (> 0)
export SQL_READ_MAX_ROWS=100                # максимум строк в результате SQLRead (> 0)
export SQL_READ_TIMEOUT_MS=3000             # таймаут SQL-запроса в миллисекундах (> 0)
export SQL_READ_MAX_RESULT_CHARS=20000      # максимальная длина сериализованного результата (> 0)
export FILE_READ_MAX_SIZE_BYTES=1048576     # максимальный размер читаемого файла в байтах (> 0)
export TOKEN_COUNT_TOKENIZER_MODEL="Qwen/Qwen3-0.6B"  # должна соответствовать OLLAMA_MODEL
```

### Потоковая генерация и отмена

Браузерный интерфейс отправляет сообщения через потоковый endpoint и отображает ответ ассистента
по мере его генерации, не дожидаясь полного ответа:

```text
POST /api/conversations/{conversation_id}/messages/stream
```

Ответ — Server-Sent Events (`Content-Type: text/event-stream`) События:

```text
event: started
data: {"generation_id":"..."}

event: delta
data: {"text":"..."}   — фрагмент текста как есть от Ollama, ноль и более раз

event: completed
data: {}

event: cancelled
data: {}

event: error
data: {"message":"..."}
```


Пользователь может остановить активную генерацию кнопкой «Остановить»:

```text
POST /api/generations/{generation_id}/cancel
```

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
