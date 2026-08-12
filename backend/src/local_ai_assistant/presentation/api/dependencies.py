from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from local_ai_assistant.application.chat_service import ChatService


def get_chat_service(request: Request) -> ChatService:
    """Возвращает ChatService, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.chat_service


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
