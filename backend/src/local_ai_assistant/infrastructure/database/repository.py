from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from local_ai_assistant.domain.conversation import Conversation
from local_ai_assistant.domain.message import Message
from local_ai_assistant.infrastructure.database.models import ConversationModel, MessageModel


class SQLAlchemyConversationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Сохраняет фабрику сессий SQLAlchemy для последующих запросов к БД."""
        self._session_factory = session_factory

    def create_conversation(self) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог с текущим временем создания и обновления."""
        now = datetime.now(UTC)
        conversation_id = uuid.uuid4()
        with self._session_factory.begin() as session:
            session.add(ConversationModel(id=conversation_id, created_at=now, updated_at=now))
        return Conversation(id=conversation_id, created_at=now, updated_at=now)

    def find_latest_conversation(self) -> Conversation | None:
        """Возвращает диалог с самым поздним updated_at или None, если диалогов ещё нет."""
        with self._session_factory() as session:
            model = session.execute(
                select(ConversationModel).order_by(ConversationModel.updated_at.desc()).limit(1)
            ).scalar_one_or_none()
            if model is None:
                return None
            return Conversation(id=model.id, created_at=model.created_at, updated_at=model.updated_at)

    def load_messages(self, conversation_id: uuid.UUID) -> Sequence[Message]:
        """Возвращает все сообщения диалога в порядке их создания."""
        with self._session_factory() as session:
            rows = (
                session.execute(
                    select(MessageModel)
                    .where(MessageModel.conversation_id == conversation_id)
                    .order_by(MessageModel.id)
                )
                .scalars()
                .all()
            )
            return tuple(Message(role=row.role, content=row.content) for row in rows)

    def append_turn(
        self,
        conversation_id: uuid.UUID,
        user_text: str,
        assistant_text: str,
    ) -> None:
        """Сохраняет пару сообщений пользователя и ассистента и обновляет время активности диалога."""
        now = datetime.now(UTC)
        with self._session_factory.begin() as session:
            session.add_all(
                [
                    MessageModel(
                        conversation_id=conversation_id,
                        role="user",
                        content=user_text,
                        created_at=now,
                    ),
                    MessageModel(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=assistant_text,
                        created_at=now,
                    ),
                ]
            )
            session.execute(
                update(ConversationModel)
                .where(ConversationModel.id == conversation_id)
                .values(updated_at=now)
            )
