from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row

from local_ai_assistant.domain.conversation import Conversation, ConversationNotFoundError
from local_ai_assistant.domain.message import Message

_INSERT_CONVERSATION = """
INSERT INTO conversations (id, user_id, created_at, updated_at)
VALUES (%s, %s, %s, %s)
"""

_SELECT_LATEST_CONVERSATION = """
SELECT id, created_at, updated_at
FROM conversations
WHERE user_id = %s
ORDER BY updated_at DESC, created_at DESC, id DESC
LIMIT 1
"""

_SELECT_ALL_CONVERSATIONS = """
SELECT id, created_at, updated_at
FROM conversations
WHERE user_id = %s
ORDER BY updated_at DESC, created_at DESC, id DESC
"""

_SELECT_CONVERSATION_BY_ID = """
SELECT id, created_at, updated_at
FROM conversations
WHERE id = %s AND user_id = %s
"""

_SELECT_MESSAGES = """
SELECT m.role, m.content
FROM messages m
JOIN conversations c ON c.id = m.conversation_id
WHERE m.conversation_id = %s AND c.user_id = %s
ORDER BY m.id ASC
"""

_INSERT_MESSAGE = """
INSERT INTO messages (conversation_id, role, content, created_at)
VALUES (%s, %s, %s, %s)
"""

_UPDATE_CONVERSATION_TIMESTAMP = """
UPDATE conversations
SET updated_at = %s
WHERE id = %s AND user_id = %s
"""

_UPDATED_AT = "updated_at"
_CREATED_AT = "created_at"
_ID = "id"
_CONTENT = "content"
_ROLE = "role"


class PsycopgConversationRepository:
    def __init__(self, database_url: str) -> None:
        """Сохраняет строку подключения к PostgreSQL для последующих запросов через psycopg."""
        self._database_url = database_url

    def create_conversation(self, user_id: uuid.UUID) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог с текущим временем создания и обновления."""
        now = datetime.now(UTC)
        conversation_id = uuid.uuid4()
        with psycopg.connect(self._database_url) as connection:
            connection.execute(_INSERT_CONVERSATION, (conversation_id, user_id, now, now))
        return Conversation(id=conversation_id, created_at=now, updated_at=now)

    def find_latest_conversation(self, user_id: uuid.UUID) -> Conversation | None:
        """Возвращает диалог пользователя с самым поздним updated_at или None, если диалогов ещё нет."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_SELECT_LATEST_CONVERSATION, (user_id,)).fetchone()
        if row is None:
            return None
        return Conversation(id=row[_ID], created_at=row[_CREATED_AT], updated_at=row[_UPDATED_AT])

    def list_conversations(self, user_id: uuid.UUID) -> Sequence[Conversation]:
        """Возвращает все диалоги пользователя, отсортированные по updated_at, created_at и id по убыванию."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            rows = connection.execute(_SELECT_ALL_CONVERSATIONS, (user_id,)).fetchall()
        return tuple(
            Conversation(id=row[_ID], created_at=row[_CREATED_AT], updated_at=row[_UPDATED_AT]) for row in rows
        )

    def find_conversation(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> Conversation | None:
        """Возвращает диалог по идентификатору, если он принадлежит пользователю, иначе None."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_SELECT_CONVERSATION_BY_ID, (conversation_id, user_id)).fetchone()
        if row is None:
            return None
        return Conversation(id=row[_ID], created_at=row[_CREATED_AT], updated_at=row[_UPDATED_AT])

    def load_messages(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> Sequence[Message]:
        """Возвращает все сообщения диалога пользователя в порядке их создания."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            rows = connection.execute(_SELECT_MESSAGES, (conversation_id, user_id)).fetchall()
        return tuple(Message(role=row[_ROLE], content=row[_CONTENT]) for row in rows)

    def append_turn(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        user_text: str,
        assistant_text: str,
    ) -> None:
        """Сохраняет пару сообщений пользователя и ассистента и обновляет время активности диалога."""
        now = datetime.now(UTC)
        with psycopg.connect(self._database_url) as connection:
            connection.execute(_UPDATE_CONVERSATION_TIMESTAMP, (now, conversation_id, user_id))
            connection.execute(_INSERT_MESSAGE, (conversation_id, "user", user_text, now))
            connection.execute(_INSERT_MESSAGE, (conversation_id, "assistant", assistant_text, now))
