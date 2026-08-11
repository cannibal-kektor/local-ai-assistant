from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    document_id: UUID
    document_title: str
    chunk_index: int
    content: str
    similarity: float


@dataclass(frozen=True, slots=True)
class PreparedChunk:
    """Фрагмент документа, подготовленный к сохранению: уже содержит эмбеддинг."""

    chunk_index: int
    content: str
    embedding: Sequence[float]


@dataclass(frozen=True, slots=True)
class IngestedDocument:
    """Результат успешной загрузки документа в базу знаний."""

    document_id: UUID
    title: str
    chunks_count: int
