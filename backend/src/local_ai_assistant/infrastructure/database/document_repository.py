from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from local_ai_assistant.domain.document import PreparedChunk, RetrievedChunk
from local_ai_assistant.ports.document_repository import DocumentRepositoryError, DocumentSaveError

_INSERT_DOCUMENT = """
INSERT INTO documents (id, title, content, created_at)
VALUES (%(id)s, %(title)s, %(content)s, %(created_at)s)
"""

_INSERT_CHUNK = """
INSERT INTO document_chunks (document_id, chunk_index, content, embedding, created_at)
VALUES (%(document_id)s, %(chunk_index)s, %(content)s, %(embedding)s, %(created_at)s)
"""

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

    def save_document(self, title: str, content: str, chunks: Sequence[PreparedChunk]) -> uuid.UUID:
        """Атомарно сохраняет документ и все его фрагменты"""
        document_id = uuid.uuid4()
        created_at = datetime.now(UTC)
        try:
            with psycopg.connect(self._database_url) as connection:
                register_vector(connection)
                connection.execute(
                    _INSERT_DOCUMENT,
                    {"id": document_id, "title": title, "content": content, "created_at": created_at},
                )
                for chunk in chunks:
                    connection.execute(
                        _INSERT_CHUNK,
                        {
                            "document_id": document_id,
                            "chunk_index": chunk.chunk_index,
                            "content": chunk.content,
                            "embedding": Vector(list(chunk.embedding)),
                            "created_at": created_at,
                        },
                    )
        except psycopg.Error as exc:
            raise DocumentSaveError(f"Не удалось сохранить документ: {exc}") from exc
        return document_id
