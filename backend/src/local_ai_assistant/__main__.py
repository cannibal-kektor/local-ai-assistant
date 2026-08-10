from __future__ import annotations

import sys

import psycopg

from local_ai_assistant.composition import build_app_services
from local_ai_assistant.config import ConfigurationError, Settings
from local_ai_assistant.presentation.console import ConsoleInterface


def main() -> int:
    """Запускает консольное приложение."""
    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return 1

    try:
        services = build_app_services(settings)
    except psycopg.Error as exc:
        reason = str(exc).splitlines()[0]
        print(f"Ошибка инициализации базы данных: {reason}", file=sys.stderr)
        return 1

    console = ConsoleInterface(
        chat_service=services.chat_service,
        auth_service=services.auth_service,
        token_quota_service=services.token_quota_service,
    )
    console.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
