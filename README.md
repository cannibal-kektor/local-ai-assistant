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
