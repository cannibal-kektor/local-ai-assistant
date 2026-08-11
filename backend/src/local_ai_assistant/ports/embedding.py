from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class EmbeddingError(Exception):
    pass


class EmbeddingClient(Protocol):
    def embed(self, text: str) -> Sequence[float]:
        """Возвращает вектор эмбеддинга переданного текста, полученный от модели эмбеддингов."""
        ...
