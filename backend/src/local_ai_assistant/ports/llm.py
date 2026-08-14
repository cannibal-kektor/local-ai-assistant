from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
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


@dataclass(frozen=True, slots=True)
class LLMTextDelta:
    """Фрагмент текста, полученный от модели в рамках потоковой генерации."""

    text: str


@dataclass(frozen=True, slots=True)
class LLMStreamCompleted:
    """Сигнализирует о завершении потоковой генерации и содержит итоговый ответ модели"""

    response: LLMResponse


LLMStreamEvent = LLMTextDelta | LLMStreamCompleted

# Проверка отмены: вызывается без аргументов и поднимает исключение, если генерация была отменена.
# Позволяет реализации generate_stream() проверять отмену на каждом полученном от провайдера чанке
# потока — не зная о конкретном механизме отмены приложения.
CancellationCheck = Callable[[], None]


class LLMClient(Protocol):
    def generate(self, messages: Sequence[AgentMessage], tools: Sequence[ToolDefinition]) -> LLMResponse:
        """Отправляет сообщения и доступные инструменты языковой модели и возвращает её ответ —
        текст и/или запрошенные вызовы инструментов — вместе с фактическим использованием токенов."""
        ...

    def generate_stream(
        self,
        messages: Sequence[AgentMessage],
        tools: Sequence[ToolDefinition],
        cancellation_check: CancellationCheck,
    ) -> Iterator[LLMStreamEvent]:
        """Отправляет сообщения и доступные инструменты языковой модели и потоково возвращает
        события генерации: текстовые фрагменты по мере поступления и, в конце, единое событие
        завершения с итоговым ответом и фактическим использованием токенов. Реализация обязана
        вызывать cancellation_check() на каждом полученном от провайдера чанке потока и закрывать
        поток провайдера при отмене или при досрочном закрытии этого итератора."""
        ...
