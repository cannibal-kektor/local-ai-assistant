from __future__ import annotations

import json
from collections.abc import Mapping

import psycopg
from psycopg import sql

from local_ai_assistant.ports.tool import ToolDefinition, ToolResult

_DEFINITION = ToolDefinition(
    name="SQLRead",
    description=(
        "Выполняет один read-only SQL-запрос к базе данных приложения PostgreSQL. "
        "Изменяющие данные запросы (INSERT/UPDATE/DELETE/CREATE/ALTER/DROP/TRUNCATE) технически "
        "запрещены и завершатся ошибкой. Если структура таблиц неизвестна, сначала можно изучить "
        "её через information_schema.tables и information_schema.columns. Результат содержит не "
        "более ограниченного числа строк и может быть усечён."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Один SQL-запрос на чтение, например SELECT ..."},
        },
        "required": ["query"],
    },
)

# Таймаут выполнения SQL-запроса (в миллисекундах)
_SET_STATEMENT_TIMEOUT = "SET statement_timeout = {}"


class SQLReadTool:
    def __init__(self, database_url: str, max_rows: int, timeout_ms: int, max_result_chars: int) -> None:
        self._database_url = database_url
        self._max_rows = max_rows
        self._timeout_ms = timeout_ms
        self._max_result_chars = max_result_chars

    @property
    def definition(self) -> ToolDefinition:
        return _DEFINITION

    def execute(self, arguments: Mapping[str, object]) -> ToolResult:
        """Выполняет запрошенный SQL-запрос в технически принудительной read-only транзакции с
        таймаутом и лимитом строк. Один SQL-запрос за вызов обеспечивается execute(..., prepare=True):
        PostgreSQL отказывается подготавливать более одной команды за раз. Мутации отклоняются
        самим PostgreSQL благодаря read-only транзакции. Ожидаемые ошибки БД возвращаются как
        ToolResult(ok=False, ...), а не поднимаются как исключения."""
        query = arguments.get("query")
        if not isinstance(query, str) or not query.strip():
            return _error_result("параметр query должен быть непустой строкой")

        try:
            with psycopg.connect(self._database_url) as connection:
                connection.read_only = True
                connection.execute(sql.SQL(_SET_STATEMENT_TIMEOUT).format(sql.Literal(self._timeout_ms)))
                cursor = connection.execute(query, prepare=True)
                columns = [column.name for column in cursor.description] if cursor.description else []
                rows = cursor.fetchmany(self._max_rows + 1) if cursor.description else []
        except psycopg.Error as exc:
            message = str(exc).strip() or "ошибка PostgreSQL"
            return _error_result(message[:500])

        truncated = len(rows) > self._max_rows
        result_rows = rows[:self._max_rows]
        return _build_result(columns, result_rows, truncated, self._max_result_chars)


def _error_result(message: str) -> ToolResult:
    return ToolResult(ok=False, content=json.dumps({"ok": False, "error": message}, ensure_ascii=False))


def _build_result(
    columns: list[str],
    rows: list[tuple[object, ...]],
    truncated: bool,
    max_result_chars: int,
) -> ToolResult:
    """Сериализует результат в компактный JSON. Если результат превышает допустимую длину,
    возвращает обычную ошибку инструмента — агент должен сузить запрос."""
    payload: dict[str, object] = {"ok": True, "columns": columns, "rows": rows, "truncated": truncated}
    text = json.dumps(
        payload,
        ensure_ascii=False,
        default=str
    )
    if len(text) > max_result_chars:
        return _error_result(
            "результат SQL-запроса слишком большой; сузьте запрос или выберите только необходимые поля"
        )
    return ToolResult(ok=True, content=text)
