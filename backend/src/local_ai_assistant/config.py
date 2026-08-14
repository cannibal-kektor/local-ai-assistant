from __future__ import annotations

import os
from dataclasses import dataclass

_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_DEFAULT_API_KEY = "ollama"
_DEFAULT_MODEL = "qwen3:0.6b"
_DEFAULT_EMBEDDING_MODEL = "qwen3-embedding:0.6b"

# Косинусное сходство математически лежит в диапазоне [-1, 1]
_MIN_COSINE_SIMILARITY = -1.0
_MAX_COSINE_SIMILARITY = 1.0


class ConfigurationError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    token_limit_per_hour: int
    rag_top_k: int
    rag_min_similarity: float
    embedding_dimension: int
    document_max_size_bytes: int
    document_chunk_size: int
    document_chunk_overlap: int
    base_url: str = _DEFAULT_BASE_URL
    api_key: str = _DEFAULT_API_KEY
    model: str = _DEFAULT_MODEL
    embedding_model: str = _DEFAULT_EMBEDDING_MODEL

    @classmethod
    def from_env(cls) -> Settings:
        """Загружает настройки приложения из переменных окружения."""
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise ConfigurationError("необходимо задать переменную окружения DATABASE_URL")
        document_chunk_size = _parse_document_chunk_size(os.environ.get("DOCUMENT_CHUNK_SIZE"))
        return cls(
            database_url=database_url,
            token_limit_per_hour=_parse_token_limit(os.environ.get("TOKEN_LIMIT_PER_HOUR")),
            rag_top_k=_parse_rag_top_k(os.environ.get("RAG_TOP_K")),
            rag_min_similarity=_parse_rag_min_similarity(os.environ.get("RAG_MIN_SIMILARITY")),
            embedding_dimension=_parse_embedding_dimension(os.environ.get("EMBEDDING_DIMENSION")),
            document_max_size_bytes=_parse_document_max_size_bytes(os.environ.get("DOCUMENT_MAX_SIZE_BYTES")),
            document_chunk_size=document_chunk_size,
            document_chunk_overlap=_parse_document_chunk_overlap(
                os.environ.get("DOCUMENT_CHUNK_OVERLAP"), document_chunk_size
            ),
            base_url=os.environ.get("OLLAMA_BASE_URL", _DEFAULT_BASE_URL),
            api_key=os.environ.get("OLLAMA_API_KEY", _DEFAULT_API_KEY),
            model=os.environ.get("OLLAMA_MODEL", _DEFAULT_MODEL),
            embedding_model=os.environ.get("OLLAMA_EMBEDDING_MODEL", _DEFAULT_EMBEDDING_MODEL),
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


def _parse_rag_top_k(raw: str | None) -> int:
    """Разбирает и проверяет значение переменной окружения RAG_TOP_K."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения RAG_TOP_K")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError("переменная окружения RAG_TOP_K должна быть целым числом") from exc
    if value <= 0:
        raise ConfigurationError("переменная окружения RAG_TOP_K должна быть больше нуля")
    return value


def _parse_embedding_dimension(raw: str | None) -> int:
    """Разбирает и проверяет значение переменной окружения EMBEDDING_DIMENSION."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения EMBEDDING_DIMENSION")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError("переменная окружения EMBEDDING_DIMENSION должна быть целым числом") from exc
    if value <= 0:
        raise ConfigurationError("переменная окружения EMBEDDING_DIMENSION должна быть больше нуля")
    return value


def _parse_rag_min_similarity(raw: str | None) -> float:
    """Разбирает и проверяет значение переменной окружения RAG_MIN_SIMILARITY."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения RAG_MIN_SIMILARITY")
    try:
        value = float(raw.strip())
    except ValueError as exc:
        raise ConfigurationError("переменная окружения RAG_MIN_SIMILARITY должна быть числом") from exc
    if not _MIN_COSINE_SIMILARITY <= value <= _MAX_COSINE_SIMILARITY:
        raise ConfigurationError(
            "переменная окружения RAG_MIN_SIMILARITY должна быть в диапазоне "
            f"от {_MIN_COSINE_SIMILARITY} до {_MAX_COSINE_SIMILARITY} (диапазон косинусного сходства)"
        )
    return value


def _parse_document_max_size_bytes(raw: str | None) -> int:
    """Разбирает и проверяет значение переменной окружения DOCUMENT_MAX_SIZE_BYTES."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения DOCUMENT_MAX_SIZE_BYTES")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(
            "переменная окружения DOCUMENT_MAX_SIZE_BYTES должна быть целым числом"
        ) from exc
    if value <= 0:
        raise ConfigurationError("переменная окружения DOCUMENT_MAX_SIZE_BYTES должна быть больше нуля")
    return value


def _parse_document_chunk_size(raw: str | None) -> int:
    """Разбирает и проверяет значение переменной окружения DOCUMENT_CHUNK_SIZE."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения DOCUMENT_CHUNK_SIZE")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError("переменная окружения DOCUMENT_CHUNK_SIZE должна быть целым числом") from exc
    if value <= 0:
        raise ConfigurationError("переменная окружения DOCUMENT_CHUNK_SIZE должна быть больше нуля")
    return value


def _parse_document_chunk_overlap(raw: str | None, chunk_size: int) -> int:
    """Разбирает и проверяет значение переменной окружения DOCUMENT_CHUNK_OVERLAP относительно
    уже разобранного DOCUMENT_CHUNK_SIZE."""
    if raw is None or not raw.strip():
        raise ConfigurationError("необходимо задать переменную окружения DOCUMENT_CHUNK_OVERLAP")
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError("переменная окружения DOCUMENT_CHUNK_OVERLAP должна быть целым числом") from exc
    if value < 0:
        raise ConfigurationError("переменная окружения DOCUMENT_CHUNK_OVERLAP должна быть не меньше нуля")
    if value >= chunk_size:
        raise ConfigurationError(
            "переменная окружения DOCUMENT_CHUNK_OVERLAP должна быть меньше DOCUMENT_CHUNK_SIZE"
        )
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
