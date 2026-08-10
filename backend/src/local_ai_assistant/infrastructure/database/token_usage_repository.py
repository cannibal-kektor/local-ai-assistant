from __future__ import annotations

from datetime import datetime
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from local_ai_assistant.domain.token_usage import TokenUsage

_UPSERT_INITIAL_USAGE = """
INSERT INTO user_token_usage (user_id, tokens_used, window_started_at)
VALUES (%s, 0, %s)
ON CONFLICT (user_id) DO UPDATE SET user_id = user_token_usage.user_id
RETURNING user_id, tokens_used, window_started_at
"""

_RESET_USAGE = """
UPDATE user_token_usage
SET tokens_used = 0, window_started_at = %s
WHERE user_id = %s AND window_started_at = %s
RETURNING user_id, tokens_used, window_started_at
"""

_INCREMENT_USAGE = """
UPDATE user_token_usage
SET tokens_used = tokens_used + %s
WHERE user_id = %s
"""

_USER_ID = "user_id"
_TOKENS_USED = "tokens_used"
_WINDOW_STARTED_AT = "window_started_at"


class PsycopgTokenUsageRepository:
    def __init__(self, database_url: str) -> None:
        """Сохраняет строку подключения к PostgreSQL для последующих запросов через psycopg."""
        self._database_url = database_url

    def get_or_create(self, user_id: UUID, now: datetime) -> TokenUsage:
        """Атомарно создаёт запись квоты пользователя, если её ещё нет, и возвращает текущее состояние."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_UPSERT_INITIAL_USAGE, (user_id, now)).fetchone()
        return _to_token_usage(row)

    def reset(
        self,
        user_id: UUID,
        expected_window_started_at: datetime,
        new_window_started_at: datetime,
    ) -> TokenUsage | None:
        """Обнуляет использованные токены, если окно не изменилось; иначе не трогает строку и возвращает None."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(
                _RESET_USAGE, (new_window_started_at, user_id, expected_window_started_at)
            ).fetchone()
        return _to_token_usage(row) if row is not None else None

    def increment(self, user_id: UUID, amount: int) -> None:
        """Атомарно увеличивает количество использованных токенов пользователя на amount."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            connection.execute(_INCREMENT_USAGE, (amount, user_id))


def _to_token_usage(row: dict) -> TokenUsage:
    return TokenUsage(
        user_id=row[_USER_ID],
        tokens_used=row[_TOKENS_USED],
        window_started_at=row[_WINDOW_STARTED_AT],
    )
