from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from local_ai_assistant.domain.message import Message


class LLMError(Exception):
    pass


class LLMClient(Protocol):
    def generate(self, messages: Sequence[Message]) -> str:
        """Отправляет сообщения языковой модели и возвращает её ответ."""
        ...
