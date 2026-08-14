from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from local_ai_assistant.domain.document import PreparedChunk, RetrievedChunk


class DocumentRepositoryError(Exception):
    pass


class DocumentSaveError(Exception):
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

    def save_document(self, title: str, content: str, chunks: Sequence[PreparedChunk]) -> UUID:
        """Атомарно сохраняет документ и все его фрагменты одной транзакцией и возвращает id документа"""
        ...
