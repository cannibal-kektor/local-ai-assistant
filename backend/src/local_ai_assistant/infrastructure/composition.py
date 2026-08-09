from __future__ import annotations

from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.database.repository import PsycopgConversationRepository
from local_ai_assistant.infrastructure.database.schema import initialize_database
from local_ai_assistant.infrastructure.ollama_openai_client import OllamaOpenAIClient
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import LLMClient


def create_conversation_repository(settings: Settings) -> ConversationRepository:
    """Создаёт схему БД и репозиторий диалогов"""
    initialize_database(settings.database_url)
    return PsycopgConversationRepository(settings.database_url)


def create_llm_client(settings: Settings) -> LLMClient:
    """Создаёт клиента для обращения к серверу Ollama."""
    return OllamaOpenAIClient(base_url=settings.base_url, api_key=settings.api_key, model=settings.model)
