from __future__ import annotations

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.composition import create_conversation_repository, create_llm_client


def build_chat_service(settings: Settings) -> ChatService:
    """Собирает ChatService из настроек приложения и реализаций инфраструктуры."""
    conversation_repository = create_conversation_repository(settings)
    llm_client = create_llm_client(settings)
    return ChatService(llm_client=llm_client, conversation_repository=conversation_repository)
