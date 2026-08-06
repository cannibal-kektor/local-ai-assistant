# Local AI Assistant

Console AI assistant that talks to a local [Ollama](https://ollama.com) server through its
OpenAI-compatible HTTP API.

## Prerequisites

- Ollama must be running (`ollama serve`, or the Ollama desktop app).
- Pull the model:

  ```bash
  ollama pull qwen3:0.6b
  ```

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e backend
```

## Run

```bash
source .venv/bin/activate
local-ai-assistant
```
or 
```bash
source .venv/bin/activate
python -m local_ai_assistant
```