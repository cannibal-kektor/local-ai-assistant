from __future__ import annotations

from collections.abc import Sequence

from local_ai_assistant.domain.document import RetrievedChunk
from local_ai_assistant.ports.document_repository import DocumentRepository
from local_ai_assistant.ports.embedding import EmbeddingClient


class RetrievalService:
    def __init__(
        self,
        embedding_client: EmbeddingClient,
        document_repository: DocumentRepository,
        top_k: int,
        min_similarity: float,
    ) -> None:
        """Сохраняет клиента эмбеддингов, репозиторий документов и параметры отбора релевантных фрагментов."""
        self._embedding_client = embedding_client
        self._document_repository = document_repository
        self._top_k = top_k
        self._min_similarity = min_similarity

    def retrieve(self, question: str) -> Sequence[RetrievedChunk]:
        """Возвращает релевантные вопросу фрагменты базы знаний либо пустой список, если таких не нашлось."""
        query_embedding = self._embedding_client.embed(question)
        return self._document_repository.find_similar(query_embedding, self._top_k, self._min_similarity)
