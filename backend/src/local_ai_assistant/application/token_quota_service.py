from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from local_ai_assistant.domain.token_usage import TokenUsage
from local_ai_assistant.ports.token_usage_repository import TokenUsageRepository

_WINDOW_DURATION = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class TokenQuotaStatus:
    limit: int
    used: int
    remaining: int
    remaining_percent: float
    reset_at: datetime


class TokenLimitExceededError(Exception):
    def __init__(self, reset_at: datetime) -> None:
        super().__init__("лимит токенов исчерпан")
        self.reset_at = reset_at


class TokenQuotaService:
    def __init__(self, repository: TokenUsageRepository, limit: int) -> None:
        self._repository = repository
        self._limit = limit

    def get_status(self, user_id: UUID) -> TokenQuotaStatus:
        """Возвращает текущее состояние квоты пользователя."""
        return self._to_status(self._current_usage(user_id))

    def ensure_available(self, user_id: UUID) -> None:
        """Поднимает TokenLimitExceededError, если часовая квота пользователя уже исчерпана."""
        status = self.get_status(user_id)
        if status.remaining <= 0:
            raise TokenLimitExceededError(status.reset_at)

    def consume(self, user_id: UUID, token_count: int) -> None:
        """Увеличивает счётчик использованных токенов пользователя."""
        self._repository.increment(user_id, token_count)

    def _current_usage(self, user_id: UUID) -> TokenUsage:
        """Возвращает состояние квоты пользователя, создавая или сбрасывая его при истечении часового окна."""
        now = datetime.now(UTC)
        usage = self._repository.get_or_create(user_id, now)
        if now < usage.window_started_at + _WINDOW_DURATION:
            return usage
        reset_usage = self._repository.reset(user_id, usage.window_started_at, now)
        if reset_usage is not None:
            return reset_usage
        # Другой запрос уже сбросил окно между чтением и попыткой сброса — используем его результат
        return self._repository.get_or_create(user_id, now)

    def _to_status(self, usage: TokenUsage) -> TokenQuotaStatus:
        """Преобразует сохранённое состояние квоты в статус, готовый для отображения пользователю."""
        remaining = max(self._limit - usage.tokens_used, 0)
        remaining_percent = round((remaining / self._limit) * 100, 1)
        reset_at = usage.window_started_at + _WINDOW_DURATION
        return TokenQuotaStatus(
            limit=self._limit,
            used=usage.tokens_used,
            remaining=remaining,
            remaining_percent=remaining_percent,
            reset_at=reset_at,
        )
