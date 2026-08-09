from __future__ import annotations

import sys

import psycopg

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import ConfigurationError, Settings
from local_ai_assistant.infrastructure.composition import create_conversation_repository, create_llm_client
from local_ai_assistant.presentation.console import ConsoleInterface


def main() -> int:
    """Запускает консольное приложение."""
    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return 1

    try:
        conversation_repository = create_conversation_repository(settings)
    except psycopg.Error as exc:
        reason = str(exc).splitlines()[0]
        print(f"Ошибка инициализации базы данных: {reason}", file=sys.stderr)
        return 1

    llm_client = create_llm_client(settings)
    chat_service = ChatService(llm_client=llm_client, conversation_repository=conversation_repository)
    console = ConsoleInterface(chat_service=chat_service)
    console.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
