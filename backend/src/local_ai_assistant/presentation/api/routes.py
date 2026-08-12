from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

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
