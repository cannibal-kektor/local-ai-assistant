from __future__ import annotations

import contextlib
from collections.abc import Callable

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.ports.llm import LLMError

_EXIT_COMMANDS = {"exit", "/exit", "/quit", "выход"}
_PROMPT = "Вы: "
_STARTUP_MESSAGE = "Локальный ИИ-ассистент. Чтобы выйти, введите exit, /exit, /quit или выход."
_GOODBYE_MESSAGE = "До свидания."
_ERROR_MESSAGE = "Ассистент: извините, при получении ответа произошла ошибка. Попробуйте ещё раз."


class ConsoleInterface:
    def __init__(
        self,
        chat_service: ChatService,
        *,
        reader: Callable[[str], str] = input,
        writer: Callable[[str], None] = print,
    ) -> None:
        """Сохраняет сервис чата и функции ввода-вывода консоли."""
        self._chat_service = chat_service
        self._reader = reader
        self._writer = writer

    def run(self) -> None:
        """Запускает основной цикл консольного интерфейса."""
        self._writer(_STARTUP_MESSAGE)
        # Ctrl+C поднимает KeyboardInterrupt — гасим его, чтобы выйти без traceback
        with contextlib.suppress(KeyboardInterrupt):
            self._loop()
        self._writer(_GOODBYE_MESSAGE)

    def _loop(self) -> None:
        """Читает ввод пользователя и обрабатывает команды выхода и запросы к ассистенту."""
        while True:
            try:
                raw_input = self._reader(_PROMPT)
            except EOFError:
                # Ctrl+D закрывает поток ввода — завершаем работу без traceback
                return
            text = raw_input.strip()
            if not text:
                continue
            if text in _EXIT_COMMANDS:
                return
            try:
                response = self._chat_service.send(text)
            except LLMError:
                self._writer(_ERROR_MESSAGE)
                continue
            self._writer(f"Ассистент: {response}")
