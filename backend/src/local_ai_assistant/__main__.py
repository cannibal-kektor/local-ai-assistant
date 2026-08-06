from __future__ import annotations

import logging
import sys

from pydantic import ValidationError
from pydantic_settings import SettingsError

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.config import ModelNotFoundError, Settings
from local_ai_assistant.infrastructure.llama_cpp_client import LlamaCppClient, ModelLoadError
from local_ai_assistant.presentation.console import ConsoleInterface


def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    try:
        settings = Settings()
    except (ValidationError, SettingsError) as exc:
        print(f"Invalid configuration:\n{exc}", file=sys.stderr)
        return 1

    try:
        model_path = settings.ensure_model_path_exists()
    except ModelNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    try:
        llm_client = LlamaCppClient(
            model_path=model_path,
            context_size=settings.context_size,
            threads=settings.threads,
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
            top_p=settings.top_p,
            verbose=settings.verbose,
        )
    except ModelLoadError as exc:
        print(f"Failed to load model: {exc}", file=sys.stderr)
        return 1

    chat_service = ChatService(llm_client=llm_client, system_prompt=settings.system_prompt)
    console = ConsoleInterface(chat_service=chat_service)
    console.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
