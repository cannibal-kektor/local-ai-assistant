from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from local_ai_assistant.domain.document import RetrievedChunk


class DocumentRepositoryError(Exception):
    pass


class DocumentRepository(Protocol):
    def find_similar(
        self,
        query_embedding: Sequence[float],
        limit: int,
        min_similarity: float,
    ) -> Sequence[RetrievedChunk]:
        """Возвращает не более limit фрагментов документов, чьё сходство с запросом
        не ниже min_similarity, упорядоченных от самого похожего к наименее похожему."""
        ...
