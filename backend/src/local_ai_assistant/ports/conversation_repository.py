from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from local_ai_assistant.domain.conversation import Conversation
from local_ai_assistant.domain.message import Message


class ConversationRepository(Protocol):
    def create_conversation(self) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог."""
        ...

    def find_latest_conversation(self) -> Conversation | None:
        """Возвращает последний по времени обновления диалог или None, если диалогов ещё нет."""
        ...

    def list_conversations(self) -> Sequence[Conversation]:
        """Возвращает все диалоги в порядке updated_at DESC, created_at DESC, id DESC."""
        ...

    def find_conversation(self, conversation_id: UUID) -> Conversation | None:
        """Возвращает диалог по идентификатору или None, если он не найден."""
        ...

    def load_messages(self, conversation_id: UUID) -> Sequence[Message]:
        """Возвращает все сообщения указанного диалога в хронологическом порядке."""
        ...

    def append_turn(
        self,
        conversation_id: UUID,
        user_text: str,
        assistant_text: str,
    ) -> None:
        """Сохраняет реплики пользователя и ассистента и обновляет время последней активности диалога."""
        ...
