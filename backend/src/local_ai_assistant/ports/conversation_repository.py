from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from local_ai_assistant.domain.conversation import Conversation
from local_ai_assistant.domain.message import Message


class ConversationRepository(Protocol):
    def create_conversation(self, user_id: UUID) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог, принадлежащий указанному пользователю."""
        ...

    def find_latest_conversation(self, user_id: UUID) -> Conversation | None:
        """Возвращает последний по времени обновления диалог пользователя или None, если диалогов ещё нет."""
        ...

    def list_conversations(self, user_id: UUID) -> Sequence[Conversation]:
        """Возвращает все диалоги пользователя в порядке updated_at DESC, created_at DESC, id DESC."""
        ...

    def find_conversation(self, user_id: UUID, conversation_id: UUID) -> Conversation | None:
        """Возвращает диалог пользователя или None, если он не найден или принадлежит другому пользователю."""
        ...

    def load_messages(self, user_id: UUID, conversation_id: UUID) -> Sequence[Message]:
        """Возвращает все сообщения диалога пользователя в хронологическом порядке."""
        ...

    def append_turn(
        self,
        user_id: UUID,
        conversation_id: UUID,
        user_text: str,
        assistant_text: str,
    ) -> None:
        """Сохраняет реплики пользователя и ассистента и обновляет время последней активности диалога."""
        ...
