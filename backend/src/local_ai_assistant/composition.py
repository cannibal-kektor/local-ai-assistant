from __future__ import annotations

from dataclasses import dataclass

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.composition import (
    create_conversation_repository,
    create_llm_client,
    create_password_hasher,
    create_user_repository,
)
from local_ai_assistant.ports.user_repository import UserRepository


@dataclass(frozen=True, slots=True)
class AppServices:
    chat_service: ChatService
    auth_service: AuthService
    user_repository: UserRepository


def build_app_services(settings: Settings) -> AppServices:
    """Собирает сервисы приложения (чат и аутентификацию) из настроек и реализаций инфраструктуры."""
    conversation_repository = create_conversation_repository(settings)
    user_repository = create_user_repository(settings)
    llm_client = create_llm_client(settings)
    password_hasher = create_password_hasher()

    chat_service = ChatService(llm_client=llm_client, conversation_repository=conversation_repository)
    auth_service = AuthService(user_repository=user_repository, password_hasher=password_hasher)

    return AppServices(chat_service=chat_service, auth_service=auth_service, user_repository=user_repository)
