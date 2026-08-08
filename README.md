# Локальный ИИ-ассистент

Консольный ИИ-ассистент, взаимодействующий с локальным сервером [Ollama](https://ollama.com)
через его OpenAI-совместимый HTTP API.

## Требования

- Ollama должна быть запущена (`ollama serve` или desktop-приложение Ollama).
- Скачайте модель:

  ```bash
  ollama pull qwen3:0.6b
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

## Запуск

```bash
source .venv/bin/activate
local-ai-assistant
```
или
```bash
source .venv/bin/activate
python -m local_ai_assistant
```
