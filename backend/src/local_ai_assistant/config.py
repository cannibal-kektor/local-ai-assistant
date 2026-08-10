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
    token_limit_per_hour: int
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
            token_limit_per_hour=_parse_token_limit(os.environ.get("TOKEN_LIMIT_PER_HOUR")),
            base_url=os.environ.get("OLLAMA_BASE_URL", _DEFAULT_BASE_URL),
            api_key=os.environ.get("OLLAMA_API_KEY", _DEFAULT_API_KEY),
            model=os.environ.get("OLLAMA_MODEL", _DEFAULT_MODEL),
        )


def _parse_token_limit(raw: str | None) -> int:
    """Разбирает и проверяет значение переменной окружения TOKEN_LIMIT_PER_HOUR."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения TOKEN_LIMIT_PER_HOUR")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(
            "переменная окружения TOKEN_LIMIT_PER_HOUR должна быть целым числом"
        ) from exc
    if value <= 0:
        raise ConfigurationError("переменная окружения TOKEN_LIMIT_PER_HOUR должна быть больше нуля")
    return value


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
