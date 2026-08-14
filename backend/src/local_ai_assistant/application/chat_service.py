from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from uuid import UUID
from contextlib import closing

from local_ai_assistant.application.cancellation import CancellationToken
from local_ai_assistant.application.generation_registry import GenerationRegistry
from local_ai_assistant.application.retrieval_service import RetrievalService
from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.application.tool_calling_agent import (
    AgentCancelledError,
    AgentExecutionError,
    AgentMaxStepsExceededError,
    AgentStreamCompleted,
    AgentTextDelta,
    ToolCallingAgent,
)
from local_ai_assistant.domain.conversation import Conversation, ConversationNotFoundError
from local_ai_assistant.domain.document import RetrievedChunk
from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import AgentMessage, LLMError

_RAG_SYSTEM_PREFIX = "Используй приведённый ниже контекст базы знаний при ответе на вопрос пользователя."
_RAG_SYSTEM_SUFFIX = (
    "Используй контекст, если он относится к вопросу пользователя. "
    "Не приписывай документам сведения, которых в них нет."
)

_LLM_ERROR_MESSAGE = "Не удалось получить ответ от локальной модели."
_AGENT_MAX_STEPS_MESSAGE = "Ассистенту потребовалось слишком много шагов для ответа."
_GENERIC_STREAM_ERROR_MESSAGE = "Внутренняя ошибка сервера. Попробуйте ещё раз позже."

logger = logging.getLogger(__name__)


class BlankInputError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ChatTextDelta:
    """Фрагмент текста ответа ассистента, готовый к немедленной потоковой отдаче клиенту."""

    text: str


@dataclass(frozen=True, slots=True)
class ChatCompleted:
    """Генерация успешно завершена, ход диалога уже сохранён в БД."""


@dataclass(frozen=True, slots=True)
class ChatCancelled:
    """Генерация отменена пользователем; ход диалога не сохранён."""


@dataclass(frozen=True, slots=True)
class ChatFailed:
    """Генерация прервана ошибкой после начала потоковой передачи; ход диалога не сохранён."""

    message: str


ChatStreamEvent = ChatTextDelta | ChatCompleted | ChatCancelled | ChatFailed


@dataclass(frozen=True, slots=True)
class ChatGeneration:
    """Начатая потоковая генерация: идентификатор для отмены и поток событий для отдачи клиенту."""

    generation_id: UUID
    events: Iterator[ChatStreamEvent]
    _registry: GenerationRegistry

    def close(self) -> None:
        """Закрывает поток событий и снимает генерацию с учёта в реестре — идемпотентно, и даже
        если события ни разу не читались (например, обрыв соединения сразу после started)."""
        self.events.close()
        self._registry.remove(self.generation_id)


class ChatService:
    def __init__(
        self,
        tool_calling_agent: ToolCallingAgent,
        conversation_repository: ConversationRepository,
        token_quota_service: TokenQuotaService,
        retrieval_service: RetrievalService,
        generation_registry: GenerationRegistry,
    ) -> None:
        """Инициализирует сервис зависимостями, необходимыми для работы с чатами и генерацией."""
        self._tool_calling_agent = tool_calling_agent
        self._conversation_repository = conversation_repository
        self._token_quota_service = token_quota_service
        self._retrieval_service = retrieval_service
        self._generation_registry = generation_registry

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
        messages = self._prepare_generation_context(user_id, conversation_id, text)

        try:
            response = self._tool_calling_agent.run(messages)
        except AgentExecutionError as exc:
            self._consume_error_usage(user_id, exc)
            raise

        self._complete_turn(
            user_id=user_id,
            conversation_id=conversation_id,
            user_text=text,
            assistant_text=response.content,
            total_tokens=response.usage.total_tokens,
        )

        return response.content

    def start_stream(self, user_id: UUID, conversation_id: UUID, user_text: str) -> ChatGeneration:
        """Инициализация потока стриминга для ассистента. Регистрирует генерацию в реестре
        активных генераций и возвращает её идентификатор вместе с ленивым потоком событий"""

        text = user_text.strip()
        messages = self._prepare_generation_context(user_id, conversation_id, text)

        generation_id, cancellation = self._generation_registry.register(user_id)

        events = self._run_stream(
            user_id,
            conversation_id,
            text,
            messages,
            generation_id,
            cancellation,
        )

        return ChatGeneration(
            generation_id=generation_id,
            events=events,
            _registry=self._generation_registry,
        )

    def _run_stream(
        self,
        user_id: UUID,
        conversation_id: UUID,
        text: str,
        messages: Sequence[AgentMessage],
        generation_id: UUID,
        cancellation: CancellationToken,
    ) -> Iterator[ChatStreamEvent]:
        """Выполняет потоковую генерацию, учитывает usage, сохраняет успешный ход и очищает
        активную генерацию из реестра по завершении — успешном, отменённом или аварийном."""
        try:
            with closing(
                    self._tool_calling_agent.run_stream(messages, cancellation)
            ) as agent_stream:
                for event in agent_stream:
                    match event:
                        case AgentTextDelta(text=delta_text):
                            yield ChatTextDelta(text=delta_text)

                        case AgentStreamCompleted(
                            content=content,
                            usage=usage,
                        ):
                            self._complete_turn(
                                user_id=user_id,
                                conversation_id=conversation_id,
                                user_text=text,
                                assistant_text=content,
                                total_tokens=usage.total_tokens,
                            )

                            yield ChatCompleted()
                            return

        except AgentExecutionError as exc:
            self._consume_error_usage(user_id, exc)

            match exc:
                case AgentCancelledError():
                    yield ChatCancelled()

                case AgentMaxStepsExceededError():
                    logger.error("Агент превысил лимит шагов выполнения: %s", exc, exc_info=exc)
                    yield ChatFailed(message=_AGENT_MAX_STEPS_MESSAGE)

                case AgentExecutionError():
                    logger.error("Сбой выполнения агента: %s", exc, exc_info=exc)
                    yield ChatFailed(message=_LLM_ERROR_MESSAGE)

        except LLMError as exc:
            logger.error("Ошибка обращения к языковой модели: %s",exc, exc_info=exc)
            yield ChatFailed(message=_LLM_ERROR_MESSAGE)

        except Exception:
            logger.exception("Непредвиденная ошибка в потоковой генерации")
            yield ChatFailed(message=_GENERIC_STREAM_ERROR_MESSAGE)

        finally:
            self._generation_registry.remove(generation_id)

    def _prepare_generation_context(
        self, user_id: UUID, conversation_id: UUID, text: str
    ) -> Sequence[AgentMessage]:
        """Инкапсулирует общую фазу валидации, проверку бизнес-правил и RAG-сборку контекста."""

        if not text:
            raise BlankInputError("текст сообщения пользователя не должен быть пустым")

        self.require_conversation(user_id, conversation_id)
        self._token_quota_service.ensure_available(user_id)

        history = self._conversation_repository.load_messages(user_id, conversation_id)
        retrieved_chunks = self._retrieval_service.retrieve(text)

        return _build_prompt(retrieved_chunks, history, text)

    def _complete_turn(
        self,
        user_id: UUID,
        conversation_id: UUID,
        user_text: str,
        assistant_text: str,
        total_tokens: int,
    ) -> None:
        """Списывает использованные токены и сохраняет успешный ход диалога."""
        self._token_quota_service.consume(user_id,total_tokens)

        self._conversation_repository.append_turn(
            user_id=user_id,
            conversation_id=conversation_id,
            user_text=user_text,
            assistant_text=assistant_text,
        )

    def _consume_error_usage(self, user_id: UUID, error: AgentExecutionError) -> None:
        """Списывает токены, фактически использованные агентом до завершения с ошибкой."""
        if error.usage.total_tokens > 0:
            self._token_quota_service.consume(user_id,error.usage.total_tokens)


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
