from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    """Описание инструмента для передачи в LLM: имя, назначение и JSON-схема параметров."""

    name: str
    description: str
    parameters: Mapping[str, object]


@dataclass(frozen=True, slots=True)
class ToolCall:
    """Запрос модели на вызов инструмента с разобранными аргументами."""

    id: str
    name: str
    arguments: Mapping[str, object]


@dataclass(frozen=True, slots=True)
class ToolResult:
    """Результат выполнения инструмента: признак успеха и текст, отправляемый обратно модели."""

    ok: bool
    content: str


class Tool(Protocol):
    @property
    def definition(self) -> ToolDefinition:
        """Возвращает описание инструмента, которое агент передаёт модели."""
        ...

    def execute(self, arguments: Mapping[str, object]) -> ToolResult:
        """Выполняет инструмент с аргументами, сгенерированными моделью. Не должен поднимать
        исключения при ожидаемых ошибках (некорректные аргументы, отсутствующий файл и т.п.) -
        такие ошибки возвращаются как ToolResult(ok=False, ...), чтобы агент мог их обработать."""
        ...
