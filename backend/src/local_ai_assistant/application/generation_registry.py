from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from uuid import UUID, uuid4

from local_ai_assistant.application.cancellation import CancellationToken


class GenerationNotFoundError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class _ActiveGeneration:
    user_id: UUID
    token: CancellationToken


class GenerationRegistry:
    """Потокобезопасный процесс-локальный реестр активных потоковых генераций."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._generations: dict[UUID, _ActiveGeneration] = {}

    def register(self, user_id: UUID) -> tuple[UUID, CancellationToken]:
        """Регистрирует новую генерацию для пользователя и возвращает её идентификатор и токен отмены."""
        generation_id = uuid4()
        token = CancellationToken()
        with self._lock:
            self._generations[generation_id] = _ActiveGeneration(user_id=user_id, token=token)
        return generation_id, token

    def cancel(self, user_id: UUID, generation_id: UUID) -> bool:
        """Отменяет активную генерацию, если она существует и принадлежит указанному пользователю."""
        with self._lock:
            generation = self._generations.get(generation_id)
            if generation is None or generation.user_id != user_id:
                return False
            generation.token.cancel()
            return True

    def remove(self, generation_id: UUID) -> None:
        """Удаляет генерацию из реестра по завершении — успешном, отменённом или аварийном."""
        with self._lock:
            self._generations.pop(generation_id, None)
