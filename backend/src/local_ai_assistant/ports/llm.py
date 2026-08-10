from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from local_ai_assistant.domain.message import Message


class LLMError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        """Возвращает суммарное количество токенов запроса и ответа."""
        return self.prompt_tokens + self.completion_tokens


class LLMClient(Protocol):
    def generate(self, messages: Sequence[Message]) -> LLMResponse:
        """Отправляет сообщения языковой модели и возвращает её ответ вместе с фактическим использованием токенов."""
        ...
