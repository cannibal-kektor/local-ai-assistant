from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    document_id: UUID
    document_title: str
    chunk_index: int
    content: str
    similarity: float
