from __future__ import annotations

from collections.abc import Sequence

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from local_ai_assistant.domain.document import RetrievedChunk
from local_ai_assistant.ports.document_repository import DocumentRepositoryError

_FIND_SIMILAR_CHUNKS = """
SELECT
    d.id AS document_id,
    d.title AS document_title,
    c.chunk_index AS chunk_index,
    c.content AS content,
    1 - (c.embedding <=> %(query_vector)s) AS similarity
FROM document_chunks c
JOIN documents d ON d.id = c.document_id
WHERE 1 - (c.embedding <=> %(query_vector)s) >= %(min_similarity)s
ORDER BY similarity DESC
LIMIT %(limit)s
"""

_DOCUMENT_ID = "document_id"
_DOCUMENT_TITLE = "document_title"
_CHUNK_INDEX = "chunk_index"
_CONTENT = "content"
_SIMILARITY = "similarity"


class PsycopgDocumentRepository:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def find_similar(
        self,
        query_embedding: Sequence[float],
        limit: int,
        min_similarity: float,
    ) -> Sequence[RetrievedChunk]:
        """Возвращает наиболее похожие по сходству фрагменты документов, удовлетворяющие порогу."""
        query_vector = Vector(list(query_embedding))
        try:
            with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
                register_vector(connection)
                rows = connection.execute(
                    _FIND_SIMILAR_CHUNKS,
                    {"query_vector": query_vector, "min_similarity": min_similarity, "limit": limit},
                ).fetchall()
        except psycopg.Error as exc:
            raise DocumentRepositoryError(f"Поиск похожих фрагментов документов завершился ошибкой: {exc}") from exc

        return tuple(
            RetrievedChunk(
                document_id=row[_DOCUMENT_ID],
                document_title=row[_DOCUMENT_TITLE],
                chunk_index=row[_CHUNK_INDEX],
                content=row[_CONTENT],
                similarity=row[_SIMILARITY],
            )
            for row in rows
        )
