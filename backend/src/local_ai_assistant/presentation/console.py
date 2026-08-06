from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.ports.llm import LLMError

logger = logging.getLogger(__name__)

_EXIT_COMMANDS = {"/exit", "/quit"}
_PROMPT = "> "
_STARTUP_MESSAGE = "Local AI Assistant. Type /exit or /quit to leave."
_GOODBYE_MESSAGE = "Goodbye."
_ERROR_MESSAGE = "LLM: sorry, something went wrong while generating a response. Please try again."


class ConsoleInterface:
    def __init__(
        self,
        chat_service: ChatService,
        *,
        reader: Callable[[str], str] = input,
        writer: Callable[[str], None] = print,
    ) -> None:
        self._chat_service = chat_service
        self._reader = reader
        self._writer = writer

    def run(self) -> None:
        self._writer(_STARTUP_MESSAGE)
        with contextlib.suppress(KeyboardInterrupt):
            self._loop()
        self._writer(_GOODBYE_MESSAGE)

    def _loop(self) -> None:
        while True:
            try:
                raw_input = self._reader(_PROMPT)
            except EOFError:
                return
            text = raw_input.strip()
            if not text:
                continue
            if text in _EXIT_COMMANDS:
                return
            try:
                response = self._chat_service.send(text)
            except LLMError as exc:
                logger.warning("Failed to generate a response: %s", exc)
                self._writer(_ERROR_MESSAGE)
                continue
            self._writer(f"LLM: {response}")
