from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from local_ai_assistant.domain.conversation import Conversation
from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import LLMClient


class BlankInputError(ValueError):
    pass


class ConversationNotFoundError(Exception):
    pass


class ChatService:
    def __init__(self, llm_client: LLMClient, conversation_repository: ConversationRepository) -> None:
        """Сохраняет клиента LLM и репозиторий диалогов, используемые для работы с чатом."""
        self._llm_client = llm_client
        self._conversation_repository = conversation_repository

    def start_new_conversation(self) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог."""
        return self._conversation_repository.create_conversation()

    def find_latest_conversation(self) -> Conversation | None:
        """Возвращает последний по времени обновления диалог или None, если диалогов ещё нет."""
        return self._conversation_repository.find_latest_conversation()

    def list_conversations(self) -> Sequence[Conversation]:
        """Возвращает все диалоги, упорядоченные от самого недавно активного к самому старому."""
        return self._conversation_repository.list_conversations()

    def require_conversation(self, conversation_id: UUID) -> Conversation:
        """Возвращает диалог по идентификатору или поднимает ConversationNotFoundError, если его нет."""
        conversation = self._conversation_repository.find_conversation(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(f"диалог {conversation_id} не найден")
        return conversation

    def load_history(self, conversation_id: UUID) -> Sequence[Message]:
        """Возвращает всю сохранённую историю сообщений указанного диалога."""
        return self._conversation_repository.load_messages(conversation_id)

    def send(self, conversation_id: UUID, user_text: str) -> str:
        """Отправляет языковой модели сохранённую историю диалога вместе с текущим
        сообщением пользователя и возвращает сгенерированный ответ."""
        text = user_text.strip()
        if not text:
            raise BlankInputError("текст сообщения пользователя не должен быть пустым")
        self.require_conversation(conversation_id)
        history = self._conversation_repository.load_messages(conversation_id)
        messages = (*history, Message(role="user", content=text))
        response = self._llm_client.generate(messages)
        # Сохраняем реплики пользователя и ассистента в БД одной операцией
        self._conversation_repository.append_turn(
            conversation_id=conversation_id,
            user_text=text,
            assistant_text=response,
        )
        return response
