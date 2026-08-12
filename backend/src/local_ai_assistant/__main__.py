from __future__ import annotations

import sys

import psycopg

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import ConfigurationError, Settings
from local_ai_assistant.infrastructure.database.repository import PsycopgConversationRepository
from local_ai_assistant.infrastructure.database.schema import initialize_database
from local_ai_assistant.infrastructure.ollama_openai_client import OllamaOpenAIClient
from local_ai_assistant.presentation.console import ConsoleInterface


def main() -> int:
    """Запускает консольное приложение."""
    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return 1

    try:
        conversation_repository = initialize_repository(settings)
    except psycopg.Error as exc:
        reason = str(exc).splitlines()[0]
        print(f"Ошибка инициализации базы данных: {reason}", file=sys.stderr)
        return 1

    llm_client = OllamaOpenAIClient(
        base_url=settings.base_url,
        api_key=settings.api_key,
        model=settings.model,
    )
    chat_service = ChatService(llm_client=llm_client, conversation_repository=conversation_repository)
    console = ConsoleInterface(chat_service=chat_service)
    console.run()
    return 0


def initialize_repository(settings: Settings) -> PsycopgConversationRepository:
    """Создаёт недостающие таблицы и индексы в БД и возвращает репозиторий диалогов."""
    initialize_database(settings.database_url)
    return PsycopgConversationRepository(settings.database_url)


if __name__ == "__main__":
    sys.exit(main())
