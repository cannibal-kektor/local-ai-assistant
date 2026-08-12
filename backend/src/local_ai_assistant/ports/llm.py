from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from local_ai_assistant.domain.message import MessageRole
from local_ai_assistant.ports.tool import ToolCall, ToolDefinition


AgentRole = MessageRole | Literal["system", "tool"]


class LLMError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AgentMessage:
    role: AgentRole
    content: str | None = None
    tool_calls: Sequence[ToolCall] = ()
    tool_call_id: str | None = None


@dataclass(frozen=True, slots=True)
class LLMResponse:
    content: str | None
    tool_calls: Sequence[ToolCall]
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        """Возвращает суммарное количество токенов запроса и ответа."""
        return self.prompt_tokens + self.completion_tokens


class LLMClient(Protocol):
    def generate(self, messages: Sequence[AgentMessage], tools: Sequence[ToolDefinition]) -> LLMResponse:
        """Отправляет сообщения и доступные инструменты языковой модели и возвращает её ответ —
        текст и/или запрошенные вызовы инструментов — вместе с фактическим использованием токенов."""
        ...
