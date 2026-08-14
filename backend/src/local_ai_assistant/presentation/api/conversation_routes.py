from __future__ import annotations

from collections.abc import Iterator
from uuid import UUID

from fastapi import APIRouter, status
from fastapi.sse import EventSourceResponse, ServerSentEvent

from local_ai_assistant.application.chat_service import (
    ChatCancelled,
    ChatCompleted,
    ChatFailed,
    ChatGeneration,
    ChatStreamEvent,
    ChatTextDelta,
)
from local_ai_assistant.presentation.api.dependencies import ChatServiceDep, CurrentUserDep
from local_ai_assistant.presentation.api.schemas import (
    ConversationOut,
    MessageOut,
    MessagesOut,
    SendMessageRequest,
    SendMessageResponse,
)

router = APIRouter(prefix="/api/conversations")


@router.get("", response_model=list[ConversationOut])
def list_conversations(chat_service: ChatServiceDep, current_user: CurrentUserDep) -> list[ConversationOut]:
    """Возвращает диалоги текущего пользователя, отсортированные от самого недавно активного к самому старому."""
    conversations = chat_service.list_conversations(current_user.id)
    return [
        ConversationOut(id=conversation.id, created_at=conversation.created_at, updated_at=conversation.updated_at)
        for conversation in conversations
    ]


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(chat_service: ChatServiceDep, current_user: CurrentUserDep) -> ConversationOut:
    """Создаёт новый пустой диалог текущего пользователя, не обращаясь к языковой модели."""
    conversation = chat_service.start_new_conversation(current_user.id)
    return ConversationOut(id=conversation.id, created_at=conversation.created_at, updated_at=conversation.updated_at)


@router.get("/{conversation_id}/messages", response_model=MessagesOut)
def get_messages(conversation_id: UUID, chat_service: ChatServiceDep, current_user: CurrentUserDep) -> MessagesOut:
    """Возвращает историю сообщений диалога текущего пользователя в хронологическом порядке."""
    chat_service.require_conversation(current_user.id, conversation_id)
    history = chat_service.load_history(current_user.id, conversation_id)
    return MessagesOut(
        conversation_id=conversation_id,
        messages=[MessageOut(role=message.role, content=message.content) for message in history],
    )


@router.post("/{conversation_id}/messages", response_model=SendMessageResponse)
def send_message(
    conversation_id: UUID,
    payload: SendMessageRequest,
    chat_service: ChatServiceDep,
    current_user: CurrentUserDep,
) -> SendMessageResponse:
    """Отправляет сообщение текущего пользователя в выбранный диалог и возвращает ответ ассистента."""
    text = payload.content.strip()
    response = chat_service.send(current_user.id, conversation_id, text)
    return SendMessageResponse(
        conversation_id=conversation_id,
        user_message=MessageOut(role="user", content=text),
        assistant_message=MessageOut(role="assistant", content=response),
    )


@router.post("/{conversation_id}/messages/stream", response_class=EventSourceResponse, response_model=None)
def send_message_stream(
    conversation_id: UUID,
    payload: SendMessageRequest,
    chat_service: ChatServiceDep,
    current_user: CurrentUserDep,
) -> Iterator[ServerSentEvent]:
    """Отправляет сообщение текущего пользователя в выбранный диалог и потоково возвращает ответ
    ассистента как Server-Sent Events (`text/event-stream`) """
    generation = chat_service.start_stream(current_user.id, conversation_id, payload.content)
    return _sse_body(generation)


def _sse_body(generation: ChatGeneration) -> Iterator[ServerSentEvent]:
    """Отдаёт событие started, затем каждое событие ChatService в виде ServerSentEvent. Закрывает
    генерацию при любом завершении итерации"""
    try:
        yield ServerSentEvent(event="started", data={"generation_id": str(generation.generation_id)})
        for event in generation.events:
            yield _to_sse_event(event)
    finally:
        generation.close()


def _to_sse_event(event: ChatStreamEvent) -> ServerSentEvent:
    """Преобразует внутреннее событие ChatService в именованное ServerSentEvent протокола SSE."""
    match event:
        case ChatTextDelta(text=text):
            return ServerSentEvent(event="delta", data={"text": text})
        case ChatCompleted():
            return ServerSentEvent(event="completed", data={})
        case ChatCancelled():
            return ServerSentEvent(event="cancelled", data={})
        case ChatFailed(message=message):
            return ServerSentEvent(event="error", data={"message": message})
        case _:
            raise AssertionError(f"неизвестный тип события потока чата: {event!r}")
