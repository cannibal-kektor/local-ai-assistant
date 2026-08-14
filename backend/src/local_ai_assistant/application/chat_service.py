from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from local_ai_assistant.application.retrieval_service import RetrievalService
from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.application.tool_calling_agent import AgentExecutionError, ToolCallingAgent
from local_ai_assistant.domain.conversation import Conversation, ConversationNotFoundError
from local_ai_assistant.domain.document import RetrievedChunk
from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import AgentMessage

_RAG_SYSTEM_PREFIX = "Используй приведённый ниже контекст базы знаний при ответе на вопрос пользователя."
_RAG_SYSTEM_SUFFIX = (
    "Используй контекст, если он относится к вопросу пользователя. "
    "Не приписывай документам сведения, которых в них нет."
)


class BlankInputError(ValueError):
    pass


class ChatService:
    def __init__(
        self,
        tool_calling_agent: ToolCallingAgent,
        conversation_repository: ConversationRepository,
        token_quota_service: TokenQuotaService,
        retrieval_service: RetrievalService,
    ) -> None:
        """Сохраняет агента с инструментами, репозиторий диалогов, сервис квоты токенов и сервис
        поиска по базе знаний, используемые для работы с чатом."""
        self._tool_calling_agent = tool_calling_agent
        self._conversation_repository = conversation_repository
        self._token_quota_service = token_quota_service
        self._retrieval_service = retrieval_service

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
        """Отправляет агенту с инструментами сохранённую историю диалога, релевантный контекст
        базы знаний (если он нашёлся) и текущее сообщение пользователя, возвращает итоговый ответ.
        Агент сам решает, какие инструменты вызвать; это может привести к нескольким обращениям
        к LLM — фактическое использование токенов агрегируется по всем из них."""
        text = user_text.strip()
        if not text:
            raise BlankInputError("текст сообщения пользователя не должен быть пустым")
        self.require_conversation(user_id, conversation_id)
        self._token_quota_service.ensure_available(user_id)
        history = self._conversation_repository.load_messages(user_id, conversation_id)
        retrieved_chunks = self._retrieval_service.retrieve(text)
        messages = _build_prompt(retrieved_chunks, history, text)
        try:
            agent_response = self._tool_calling_agent.run(messages)
        except AgentExecutionError as exc:
            # Уже потраченные до сбоя токены не теряются, даже если итоговый ответ не сформирован.
            if exc.usage.total_tokens > 0:
                self._token_quota_service.consume(user_id, exc.usage.total_tokens)
            raise
        self._token_quota_service.consume(user_id, agent_response.usage.total_tokens)
        # Сохраняем реплики пользователя и ассистента в БД одной операцией.
        self._conversation_repository.append_turn(
            user_id=user_id,
            conversation_id=conversation_id,
            user_text=text,
            assistant_text=agent_response.content,
        )
        return agent_response.content


def _build_prompt(
    chunks: Sequence[RetrievedChunk],
    history: Sequence[Message],
    user_text: str,
) -> tuple[AgentMessage, ...]:
    """Собирает временный список сообщений для агента: RAG-контекст (если найден), история диалога
    и текущее сообщение пользователя."""
    user_message = AgentMessage(role="user", content=user_text)
    history_messages = tuple(AgentMessage(role=message.role, content=message.content) for message in history)
    if not chunks:
        return (*history_messages, user_message)
    return (_build_rag_system_message(chunks), *history_messages, user_message)


def _build_rag_system_message(chunks: Sequence[RetrievedChunk]) -> AgentMessage:
    """Формирует временное системное сообщение с текстом найденных фрагментов базы знаний."""
    blocks = "\n\n".join(
        f"[Документ: «{chunk.document_title}», фрагмент {chunk.chunk_index}]\n{chunk.content}" for chunk in chunks
    )
    content = f"{_RAG_SYSTEM_PREFIX}\n\nКонтекст базы знаний:\n\n{blocks}\n\n{_RAG_SYSTEM_SUFFIX}"
    return AgentMessage(role="system", content=content)
