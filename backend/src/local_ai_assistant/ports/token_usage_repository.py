from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from local_ai_assistant.domain.token_usage import TokenUsage


class TokenUsageRepository(Protocol):
    def get_or_create(self, user_id: UUID, now: datetime) -> TokenUsage:
        """Возвращает текущее состояние квоты пользователя, создавая новую запись, если её ещё нет."""
        ...

    def reset(
        self,
        user_id: UUID,
        expected_window_started_at: datetime,
        new_window_started_at: datetime,
    ) -> TokenUsage | None:
        """Обнуляет использованные токены, если окно всё ещё равно expected_window_started_at, иначе None."""
        ...

    def increment(self, user_id: UUID, amount: int) -> None:
        """Увеличивает количество использованных токенов пользователя."""
        ...
