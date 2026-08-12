from __future__ import annotations

import contextlib
from collections.abc import Callable
from uuid import UUID

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMError

_EXIT_COMMANDS = {"exit", "/exit", "/quit", "выход"}
_PROMPT = "Вы: "
_STARTUP_MESSAGE = "Локальный ИИ-ассистент. Чтобы выйти, введите exit, /exit, /quit или выход."
_GOODBYE_MESSAGE = "До свидания."
_ERROR_MESSAGE = "Ассистент: извините, при получении ответа произошла ошибка. Попробуйте ещё раз."
_MENU_PROMPT = "Выберите вариант (1 или 2): "
_MENU_MESSAGE = "1. Продолжить последний диалог\n2. Начать новый диалог"
_INVALID_OPTION_MESSAGE = "Введите 1 или 2."

_ROLE_LABELS = {"user": "Вы", "assistant": "Ассистент"}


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
            conversation_id = self._select_conversation()
            if conversation_id is not None:
                self._loop(conversation_id)
        self._writer(_GOODBYE_MESSAGE)

    def _select_conversation(self) -> UUID | None:
        """Предлагает продолжить последний диалог или начать новый и возвращает его id."""
        latest = self._chat_service.find_latest_conversation()
        # Если сохранённых диалогов ещё нет, меню не показываем и сразу создаём новый
        if latest is None:
            return self._chat_service.start_new_conversation().id

        self._writer(_MENU_MESSAGE)
        while True:
            try:
                raw_choice = self._reader(_MENU_PROMPT)
            except EOFError:
                return None
            choice = raw_choice.strip()
            if choice == "1":
                self._print_history(latest.id)
                return latest.id
            if choice == "2":
                return self._chat_service.start_new_conversation().id
            self._writer(_INVALID_OPTION_MESSAGE)

    def _print_history(self, conversation_id: UUID) -> None:
        """Выводит в консоль всю сохранённую переписку выбранного диалога."""
        for message in self._chat_service.load_history(conversation_id):
            self._writer(f"{_role_label(message)}: {message.content}")

    def _loop(self, conversation_id: UUID) -> None:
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
                response = self._chat_service.send(conversation_id, text)
            except LLMError:
                self._writer(_ERROR_MESSAGE)
                continue
            self._writer(f"Ассистент: {response}")


def _role_label(message: Message) -> str:
    """Возвращает русскую подпись роли сообщения для вывода в консоль."""
    return _ROLE_LABELS[message.role]
