from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import psycopg
from psycopg.rows import dict_row

from local_ai_assistant.domain.conversation import Conversation
from local_ai_assistant.domain.message import Message

_INSERT_CONVERSATION = """
INSERT INTO conversations (id, created_at, updated_at)
VALUES (%s, %s, %s)
"""

_SELECT_LATEST_CONVERSATION = """
SELECT id, created_at, updated_at
FROM conversations
ORDER BY updated_at DESC
LIMIT 1
"""

_SELECT_MESSAGES = """
SELECT role, content
FROM messages
WHERE conversation_id = %s
ORDER BY id ASC
"""

_INSERT_MESSAGE = """
INSERT INTO messages (conversation_id, role, content, created_at)
VALUES (%s, %s, %s, %s)
"""

_UPDATE_CONVERSATION_TIMESTAMP = """
UPDATE conversations
SET updated_at = %s
WHERE id = %s
"""


class PsycopgConversationRepository:
    def __init__(self, database_url: str) -> None:
        """Сохраняет строку подключения к PostgreSQL для последующих запросов через psycopg."""
        self._database_url = database_url

    def create_conversation(self) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог с текущим временем создания и обновления."""
        now = datetime.now(UTC)
        conversation_id = uuid.uuid4()
        with psycopg.connect(self._database_url) as connection:
            connection.execute(_INSERT_CONVERSATION, (conversation_id, now, now))
        return Conversation(id=conversation_id, created_at=now, updated_at=now)

    def find_latest_conversation(self) -> Conversation | None:
        """Возвращает диалог с самым поздним updated_at или None, если диалогов ещё нет."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_SELECT_LATEST_CONVERSATION).fetchone()
        if row is None:
            return None
        return Conversation(id=row["id"], created_at=row["created_at"], updated_at=row["updated_at"])

    def load_messages(self, conversation_id: uuid.UUID) -> Sequence[Message]:
        """Возвращает все сообщения диалога в порядке их создания."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            rows = connection.execute(_SELECT_MESSAGES, (conversation_id,)).fetchall()
        return tuple(Message(role=row["role"], content=row["content"]) for row in rows)

    def append_turn(
        self,
        conversation_id: uuid.UUID,
        user_text: str,
        assistant_text: str,
    ) -> None:
        """Сохраняет пару сообщений пользователя и ассистента и обновляет время активности диалога."""
        now = datetime.now(UTC)
        with psycopg.connect(self._database_url) as connection:
            connection.execute(_INSERT_MESSAGE, (conversation_id, "user", user_text, now))
            connection.execute(_INSERT_MESSAGE, (conversation_id, "assistant", assistant_text, now))
            connection.execute(_UPDATE_CONVERSATION_TIMESTAMP, (now, conversation_id))
