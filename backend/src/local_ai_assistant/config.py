from __future__ import annotations

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]

DEFAULT_MODEL_PATH = Path("models/qwen2.5-0.5b-instruct-q4_k_m.gguf")


class ModelNotFoundError(RuntimeError):
    pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AI_CHAT_",
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    model_path: Path = DEFAULT_MODEL_PATH
    context_size: int = 2048
    threads: int = 4
    max_tokens: int = 256
    temperature: float = 0.7
    top_p: float = 0.9
    verbose: bool = False
    system_prompt: str = "You are a concise and helpful AI assistant."

    @field_validator("context_size", "threads", "max_tokens")
    @classmethod
    def _validate_positive(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("must be greater than 0")
        return value

    @field_validator("temperature")
    @classmethod
    def _validate_temperature(cls, value: float) -> float:
        if not 0.0 <= value <= 2.0:
            raise ValueError("temperature must be between 0.0 and 2.0")
        return value

    @field_validator("top_p")
    @classmethod
    def _validate_top_p(cls, value: float) -> float:
        if not 0.0 < value <= 1.0:
            raise ValueError("top_p must be greater than 0.0 and at most 1.0")
        return value

    def resolved_model_path(self) -> Path:
        if self.model_path.is_absolute():
            return self.model_path
        return BACKEND_DIR / self.model_path

    def ensure_model_path_exists(self) -> Path:
        path = self.resolved_model_path()
        if not path.is_file():
            raise ModelNotFoundError(
                f"Model file not found at {path}. "
                "Run 'python backend/scripts/download_model.py' (or 'make download-model') first."
            )
        return path
