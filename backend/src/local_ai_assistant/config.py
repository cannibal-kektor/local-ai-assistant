from __future__ import annotations

import os
from dataclasses import dataclass

_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_DEFAULT_API_KEY = "ollama"
_DEFAULT_MODEL = "qwen3:0.6b"


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str = _DEFAULT_BASE_URL
    api_key: str = _DEFAULT_API_KEY
    model: str = _DEFAULT_MODEL

    @classmethod
    def from_env(cls) -> Settings:
        """Загружает настройки приложения из переменных окружения."""
        return cls(
            base_url=os.environ.get("OLLAMA_BASE_URL", _DEFAULT_BASE_URL),
            api_key=os.environ.get("OLLAMA_API_KEY", _DEFAULT_API_KEY),
            model=os.environ.get("OLLAMA_MODEL", _DEFAULT_MODEL),
        )
