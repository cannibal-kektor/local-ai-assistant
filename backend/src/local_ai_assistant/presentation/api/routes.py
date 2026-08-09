from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

from local_ai_assistant.presentation.api.dependencies import ChatServiceDep
from local_ai_assistant.presentation.api.schemas import (
    ConversationOut,
    MessageOut,
    MessagesOut,
    SendMessageRequest,
    SendMessageResponse,
)

router = APIRouter(prefix="/api/conversations")


@router.get("", response_model=list[ConversationOut])
def list_conversations(chat_service: ChatServiceDep) -> list[ConversationOut]:
    """Возвращает все диалоги, отсортированные от самого недавно активного к самому старому."""
    conversations = chat_service.list_conversations()
    return [
        ConversationOut(id=conversation.id, created_at=conversation.created_at, updated_at=conversation.updated_at)
        for conversation in conversations
    ]


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(chat_service: ChatServiceDep) -> ConversationOut:
    """Создаёт новый пустой диалог, не обращаясь к языковой модели."""
    conversation = chat_service.start_new_conversation()
    return ConversationOut(id=conversation.id, created_at=conversation.created_at, updated_at=conversation.updated_at)


@router.get("/{conversation_id}/messages", response_model=MessagesOut)
def get_messages(conversation_id: UUID, chat_service: ChatServiceDep) -> MessagesOut:
    """Возвращает историю сообщений выбранного диалога в хронологическом порядке."""
    chat_service.require_conversation(conversation_id)
    history = chat_service.load_history(conversation_id)
    return MessagesOut(
        conversation_id=conversation_id,
        messages=[MessageOut(role=message.role, content=message.content) for message in history],
    )


@router.post("/{conversation_id}/messages", response_model=SendMessageResponse)
def send_message(
    conversation_id: UUID,
    payload: SendMessageRequest,
    chat_service: ChatServiceDep,
) -> SendMessageResponse:
    """Отправляет сообщение пользователя в выбранный диалог и возвращает ответ ассистента."""
    text = payload.content.strip()
    response = chat_service.send(conversation_id, text)
    return SendMessageResponse(
        conversation_id=conversation_id,
        user_message=MessageOut(role="user", content=text),
        assistant_message=MessageOut(role="assistant", content=response),
    )
