from __future__ import annotations

from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.database.conversation_repository import PsycopgConversationRepository
from local_ai_assistant.infrastructure.database.schema import initialize_database
from local_ai_assistant.infrastructure.database.token_usage_repository import PsycopgTokenUsageRepository
from local_ai_assistant.infrastructure.database.user_repository import PsycopgUserRepository
from local_ai_assistant.infrastructure.ollama_openai_client import OllamaOpenAIClient
from local_ai_assistant.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from local_ai_assistant.ports.conversation_repository import ConversationRepository
from local_ai_assistant.ports.llm import LLMClient
from local_ai_assistant.ports.password_hasher import PasswordHasher
from local_ai_assistant.ports.token_usage_repository import TokenUsageRepository
from local_ai_assistant.ports.user_repository import UserRepository


def create_conversation_repository(settings: Settings) -> ConversationRepository:
    """Создаёт схему БД и репозиторий диалогов"""
    initialize_database(settings.database_url)
    return PsycopgConversationRepository(settings.database_url)


def create_user_repository(settings: Settings) -> UserRepository:
    """Создаёт репозиторий пользователей"""
    return PsycopgUserRepository(settings.database_url)


def create_token_usage_repository(settings: Settings) -> TokenUsageRepository:
    """Создаёт репозиторий состояния часовой квоты токенов"""
    return PsycopgTokenUsageRepository(settings.database_url)


def create_llm_client(settings: Settings) -> LLMClient:
    """Создаёт клиента для обращения к серверу Ollama."""
    return OllamaOpenAIClient(base_url=settings.base_url, api_key=settings.api_key, model=settings.model)


def create_password_hasher() -> PasswordHasher:
    """Создаёт хешер паролей на основе bcrypt."""
    return BcryptPasswordHasher()
