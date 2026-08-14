from __future__ import annotations

from threading import Event


class GenerationCancelledError(Exception):
    pass


class CancellationToken:
    def __init__(self) -> None:
        self._event = Event()

    def cancel(self) -> None:
        """Помечает генерацию как отменённую. Потокобезопасно, идемпотентно."""
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        """Поднимает GenerationCancelledError, если генерация была отменена."""
        if self._event.is_set():
            raise GenerationCancelledError("генерация отменена пользователем")
