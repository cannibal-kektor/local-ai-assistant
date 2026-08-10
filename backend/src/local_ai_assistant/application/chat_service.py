from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.domain.conversation import Conversation, ConversationNotFoundError
from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import LLMClient


class BlankInputError(ValueError):
    pass


class ChatService:
    def __init__(
        self,
        llm_client: LLMClient,
        conversation_repository: ConversationRepository,
        token_quota_service: TokenQuotaService,
    ) -> None:
        """Сохраняет клиента LLM, репозиторий диалогов и сервис квоты токенов, используемые для работы с чатом."""
        self._llm_client = llm_client
        self._conversation_repository = conversation_repository
        self._token_quota_service = token_quota_service

    def start_new_conversation(self, user_id: UUID) -> Conversation:
        """Создаёт и сохраняет новый пустой диалог, принадлежащий указанному пользователю."""
        return self._conversation_repository.create_conversation(user_id)

    def find_latest_conversation(self, user_id: UUID) -> Conversation | None:
        """Возвращает последний по времени обновления диалог пользователя или None, если диалогов ещё нет."""
        return self._conversation_repository.find_latest_conversation(user_id)

    def list_conversations(self, user_id: UUID) -> Sequence[Conversation]:
        """Возвращает все диалоги пользователя, упорядоченные от самого недавно активного к самому старому."""
        return self._conversation_repository.list_conversations(user_id)

    def require_conversation(self, user_id: UUID, conversation_id: UUID) -> Conversation:
        """Возвращает диалог пользователя по идентификатору или поднимает ConversationNotFoundError, если его нет."""
        conversation = self._conversation_repository.find_conversation(user_id, conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(f"диалог {conversation_id} не найден")
        return conversation

    def load_history(self, user_id: UUID, conversation_id: UUID) -> Sequence[Message]:
        """Возвращает всю сохранённую историю сообщений указанного диалога пользователя."""
        return self._conversation_repository.load_messages(user_id, conversation_id)

    def send(self, user_id: UUID, conversation_id: UUID, user_text: str) -> str:
        """Отправляет языковой модели сохранённую историю диалога вместе с текущим
        сообщением пользователя и возвращает сгенерированный ответ."""
        text = user_text.strip()
        if not text:
            raise BlankInputError("текст сообщения пользователя не должен быть пустым")
        self.require_conversation(user_id, conversation_id)
        self._token_quota_service.ensure_available(user_id)
        history = self._conversation_repository.load_messages(user_id, conversation_id)
        messages = (*history, Message(role="user", content=text))
        response = self._llm_client.generate(messages)
        self._token_quota_service.consume(user_id, response.total_tokens)
        # Сохраняем реплики пользователя и ассистента в БД одной операцией
        self._conversation_repository.append_turn(
            user_id=user_id,
            conversation_id=conversation_id,
            user_text=text,
            assistant_text=response.content,
        )
        return response.content
