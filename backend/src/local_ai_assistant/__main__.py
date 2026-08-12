from __future__ import annotations

import sys

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.ollama_openai_client import OllamaOpenAIClient
from local_ai_assistant.presentation.console import ConsoleInterface


def main() -> int:
    settings = Settings.from_env()
    llm_client = OllamaOpenAIClient(
        base_url=settings.base_url,
        api_key=settings.api_key,
        model=settings.model,
    )
    chat_service = ChatService(llm_client=llm_client)
    console = ConsoleInterface(chat_service=chat_service)
    console.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
