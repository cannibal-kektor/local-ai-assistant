from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, field_serializer


class ConversationOut(BaseModel):
    """Диалог в ответах API: идентификатор и время создания/последней активности."""

    id: UUID
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    """Одно сообщение диалога в ответах API."""

    role: Literal["user", "assistant"]
    content: str


class MessagesOut(BaseModel):
    """История сообщений выбранного диалога."""

    conversation_id: UUID
    messages: list[MessageOut]


class SendMessageRequest(BaseModel):
    """Тело запроса на отправку нового сообщения пользователя."""

    content: str


class SendMessageResponse(BaseModel):
    """Ответ на отправку сообщения: сохранённая реплика пользователя и ответ ассистента."""

    conversation_id: UUID
    user_message: MessageOut
    assistant_message: MessageOut


class LoginRequest(BaseModel):
    """Тело запроса на вход: имя пользователя и пароль."""

    username: str
    password: str


class LoginResponse(BaseModel):
    """Ответ на успешный вход: имя аутентифицированного пользователя."""

    username: str


class LogoutResponse(BaseModel):
    """Ответ на выход из системы."""

    detail: str


class UploadDocumentResponse(BaseModel):
    """Ответ на успешную загрузку документа: идентификатор, имя файла и число фрагментов."""

    document_id: UUID
    filename: str
    chunks_count: int


class TokenUsageOut(BaseModel):
    """Текущее состояние часовой квоты токенов пользователя."""

    limit: int
    used: int
    remaining: int
    remaining_percent: float
    reset_at: datetime
