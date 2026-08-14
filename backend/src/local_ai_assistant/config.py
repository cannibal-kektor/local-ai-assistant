from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_DEFAULT_API_KEY = "ollama"
_DEFAULT_MODEL = "qwen3:0.6b"
_DEFAULT_EMBEDDING_MODEL = "qwen3-embedding:0.6b"
_DEFAULT_AGENT_MAX_STEPS = 5
_DEFAULT_SQL_READ_MAX_ROWS = 100
_DEFAULT_SQL_READ_TIMEOUT_MS = 3000
_DEFAULT_SQL_READ_MAX_RESULT_CHARS = 20000
_DEFAULT_FILE_READ_MAX_SIZE_BYTES = 1048576
_DEFAULT_TOKEN_COUNT_TOKENIZER_MODEL = "Qwen/Qwen3-0.6B"

# Косинусное сходство математически лежит в диапазоне [-1, 1]
_MIN_COSINE_SIMILARITY = -1.0
_MAX_COSINE_SIMILARITY = 1.0


class ConfigurationError(Exception):
    pass


def _required_str(name: str) -> str:
    """Возвращает непустое значение обязательной строковой переменной окружения."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigurationError(f"необходимо задать переменную окружения {name}")
    return value


def _str_with_default(name: str, default: str) -> str:
    """Возвращает значение необязательной строковой переменной окружения либо значение по
    умолчанию, если переменная не задана или содержит только пробелы."""
    value = os.environ.get(name, "").strip()
    return value or default


def _positive_int(name: str, default: int | None = None) -> int:
    """Разбирает и проверяет целочисленную переменную окружения, значение которой должно быть
    больше нуля. Если переменная не задана или пуста, возвращает default (если он указан), иначе
    поднимает ConfigurationError. Явно заданное некорректное значение (не целое число или <= 0)
    всегда поднимает ConfigurationError, даже если default указан."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        if default is not None:
            return default
        raise ConfigurationError(f"необходимо задать переменную окружения {name}")
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"переменная окружения {name} должна быть целым числом") from exc
    if value <= 0:
        raise ConfigurationError(f"переменная окружения {name} должна быть больше нуля")
    return value


def _float_in_range(name: str, minimum: float, maximum: float) -> float:
    """Разбирает и проверяет обязательную вещественную переменную окружения, значение которой
    должно лежать в диапазоне [minimum, maximum]."""
    raw = _required_str(name)
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigurationError(f"переменная окружения {name} должна быть числом") from exc
    if not minimum <= value <= maximum:
        raise ConfigurationError(
            f"переменная окружения {name} должна быть в диапазоне от {minimum} до {maximum}"
        )
    return value


def _existing_directory(name: str) -> str:
    """Возвращает абсолютный путь к каталогу, заданному переменной окружения, если он существует
    на момент запуска приложения. Каталог не создаётся автоматически."""
    raw = _required_str(name)
    path = Path(raw).expanduser()
    if not path.is_dir():
        raise ConfigurationError(f"каталог, указанный в переменной окружения {name}, не существует")
    return str(path.resolve())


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
    file_read_root: str
    base_url: str = _DEFAULT_BASE_URL
    api_key: str = _DEFAULT_API_KEY
    model: str = _DEFAULT_MODEL
    embedding_model: str = _DEFAULT_EMBEDDING_MODEL
    agent_max_steps: int = _DEFAULT_AGENT_MAX_STEPS
    sql_read_max_rows: int = _DEFAULT_SQL_READ_MAX_ROWS
    sql_read_timeout_ms: int = _DEFAULT_SQL_READ_TIMEOUT_MS
    sql_read_max_result_chars: int = _DEFAULT_SQL_READ_MAX_RESULT_CHARS
    file_read_max_size_bytes: int = _DEFAULT_FILE_READ_MAX_SIZE_BYTES
    token_count_tokenizer_model: str = _DEFAULT_TOKEN_COUNT_TOKENIZER_MODEL

    @classmethod
    def from_env(cls) -> Settings:
        """Загружает настройки приложения из переменных окружения."""
        document_chunk_size = _positive_int("DOCUMENT_CHUNK_SIZE")
        return cls(
            database_url=_required_str("DATABASE_URL"),
            token_limit_per_hour=_positive_int("TOKEN_LIMIT_PER_HOUR"),
            rag_top_k=_positive_int("RAG_TOP_K"),
            rag_min_similarity=_float_in_range("RAG_MIN_SIMILARITY", _MIN_COSINE_SIMILARITY, _MAX_COSINE_SIMILARITY),
            embedding_dimension=_positive_int("EMBEDDING_DIMENSION"),
            document_max_size_bytes=_positive_int("DOCUMENT_MAX_SIZE_BYTES"),
            document_chunk_size=document_chunk_size,
            document_chunk_overlap=_parse_document_chunk_overlap(document_chunk_size),
            file_read_root=_existing_directory("FILE_READ_ROOT"),
            base_url=_str_with_default("OLLAMA_BASE_URL", _DEFAULT_BASE_URL),
            api_key=_str_with_default("OLLAMA_API_KEY", _DEFAULT_API_KEY),
            model=_str_with_default("OLLAMA_MODEL", _DEFAULT_MODEL),
            embedding_model=_str_with_default("OLLAMA_EMBEDDING_MODEL", _DEFAULT_EMBEDDING_MODEL),
            agent_max_steps=_positive_int("AGENT_MAX_STEPS", _DEFAULT_AGENT_MAX_STEPS),
            sql_read_max_rows=_positive_int("SQL_READ_MAX_ROWS", _DEFAULT_SQL_READ_MAX_ROWS),
            sql_read_timeout_ms=_positive_int("SQL_READ_TIMEOUT_MS", _DEFAULT_SQL_READ_TIMEOUT_MS),
            sql_read_max_result_chars=_positive_int("SQL_READ_MAX_RESULT_CHARS", _DEFAULT_SQL_READ_MAX_RESULT_CHARS),
            file_read_max_size_bytes=_positive_int("FILE_READ_MAX_SIZE_BYTES", _DEFAULT_FILE_READ_MAX_SIZE_BYTES),
            token_count_tokenizer_model=_str_with_default("TOKEN_COUNT_TOKENIZER_MODEL",_DEFAULT_TOKEN_COUNT_TOKENIZER_MODEL)
        )


def _parse_document_chunk_overlap(chunk_size: int) -> int:
    """Разбирает и проверяет DOCUMENT_CHUNK_OVERLAP относительно уже разобранного
    DOCUMENT_CHUNK_SIZE. DOCUMENT_CHUNK_OVERLAP < DOCUMENT_CHUNK_SIZE."""
    raw = _required_str("DOCUMENT_CHUNK_OVERLAP")
    try:
        value = int(raw)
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
        return cls(session_secret=_required_str("SESSION_SECRET"))
