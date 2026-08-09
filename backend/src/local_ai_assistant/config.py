from __future__ import annotations

import os
from dataclasses import dataclass

_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_DEFAULT_API_KEY = "ollama"
_DEFAULT_MODEL = "qwen3:0.6b"


class ConfigurationError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    base_url: str = _DEFAULT_BASE_URL
    api_key: str = _DEFAULT_API_KEY
    model: str = _DEFAULT_MODEL

    @classmethod
    def from_env(cls) -> Settings:
        """Загружает настройки приложения из переменных окружения."""
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise ConfigurationError("необходимо задать переменную окружения DATABASE_URL")
        return cls(
            database_url=database_url,
            base_url=os.environ.get("OLLAMA_BASE_URL", _DEFAULT_BASE_URL),
            api_key=os.environ.get("OLLAMA_API_KEY", _DEFAULT_API_KEY),
            model=os.environ.get("OLLAMA_MODEL", _DEFAULT_MODEL),
        )


@dataclass(frozen=True, slots=True)
class WebSettings:
    session_secret: str

    @classmethod
    def from_env(cls) -> WebSettings:
        """Загружает секрет для подписи сессионных cookie из переменных окружения."""
        session_secret = os.environ.get("SESSION_SECRET", "").strip()
        if not session_secret:
            raise ConfigurationError("необходимо задать переменную окружения SESSION_SECRET")
        return cls(session_secret=session_secret)
