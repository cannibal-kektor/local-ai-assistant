from __future__ import annotations

from typing import Protocol
from uuid import UUID

from local_ai_assistant.domain.user import User


class UserRepository(Protocol):
    def find_by_username(self, username: str) -> User | None:
        """Возвращает пользователя по имени или None, если он не найден."""
        ...

    def find_by_id(self, user_id: UUID) -> User | None:
        """Возвращает пользователя по идентификатору или None, если он не найден."""
        ...
