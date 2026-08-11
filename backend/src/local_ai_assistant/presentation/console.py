from __future__ import annotations

import contextlib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from getpass import getpass
from uuid import UUID

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.application.token_quota_service import (
    TokenLimitExceededError,
    TokenQuotaService,
    TokenQuotaStatus,
)
from local_ai_assistant.domain.message import Message
from local_ai_assistant.domain.user import User
from local_ai_assistant.ports.document_repository import DocumentRepositoryError
from local_ai_assistant.ports.embedding import EmbeddingError
from local_ai_assistant.ports.llm import LLMError

_EXIT_COMMANDS = {"exit", "/exit", "/quit", "выход"}
_PROMPT = "Вы: "
_USERNAME_PROMPT = "Имя пользователя: "
_PASSWORD_PROMPT = "Пароль: "
_INVALID_CREDENTIALS_MESSAGE = "Неверное имя пользователя или пароль."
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
        auth_service: AuthService,
        token_quota_service: TokenQuotaService,
    ) -> None:
        """Сохраняет сервисы чата, аутентификации и квоты токенов, используемые консольным интерфейсом."""
        self._chat_service = chat_service
        self._auth_service = auth_service
        self._token_quota_service = token_quota_service
        self._reader = input
        self._password_reader = getpass
        self._writer = print

    def run(self) -> None:
        """Запускает основной цикл консольного интерфейса: сначала аутентификацию, затем чат."""
        self._writer(_STARTUP_MESSAGE)
        # Ctrl+C поднимает KeyboardInterrupt — гасим его, чтобы выйти без traceback
        with contextlib.suppress(KeyboardInterrupt):
            user = self._authenticate()
            if user is not None:
                self._writer(_format_quota_status(self._token_quota_service.get_status(user.id)))
                conversation_id = self._select_conversation(user.id)
                if conversation_id is not None:
                    self._loop(user.id, conversation_id)
        self._writer(_GOODBYE_MESSAGE)

    def _authenticate(self) -> User | None:
        """Запрашивает имя пользователя и пароль до успешной аутентификации через AuthService."""
        while True:
            try:
                username = self._reader(_USERNAME_PROMPT)
                password = self._password_reader(_PASSWORD_PROMPT)
            except EOFError:
                return None
            user = self._auth_service.authenticate(username.strip(), password)
            if user is not None:
                return user
            self._writer(_INVALID_CREDENTIALS_MESSAGE)

    def _select_conversation(self, user_id: UUID) -> UUID | None:
        """Предлагает продолжить последний диалог пользователя или начать новый и возвращает его id."""
        latest = self._chat_service.find_latest_conversation(user_id)
        # Если сохранённых диалогов ещё нет, меню не показываем и сразу создаём новый
        if latest is None:
            return self._chat_service.start_new_conversation(user_id).id

        self._writer(_MENU_MESSAGE)
        while True:
            try:
                raw_choice = self._reader(_MENU_PROMPT)
            except EOFError:
                return None
            choice = raw_choice.strip()
            if choice == "1":
                self._print_history(user_id, latest.id)
                return latest.id
            if choice == "2":
                return self._chat_service.start_new_conversation(user_id).id
            self._writer(_INVALID_OPTION_MESSAGE)

    def _print_history(self, user_id: UUID, conversation_id: UUID) -> None:
        """Выводит в консоль всю сохранённую переписку выбранного диалога."""
        for message in self._chat_service.load_history(user_id, conversation_id):
            self._writer(f"{_role_label(message)}: {message.content}")

    def _loop(self, user_id: UUID, conversation_id: UUID) -> None:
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
                response = self._chat_service.send(user_id, conversation_id, text)
            except TokenLimitExceededError as exc:
                self._writer(_format_quota_exceeded(exc.reset_at))
                continue
            except (LLMError, EmbeddingError, DocumentRepositoryError):
                self._writer(_ERROR_MESSAGE)
                continue
            self._writer(f"Ассистент: {response}")
            self._writer(_format_quota_status(self._token_quota_service.get_status(user_id)))


def _role_label(message: Message) -> str:
    """Возвращает русскую подпись роли сообщения для вывода в консоль."""
    return _ROLE_LABELS[message.role]


def _format_quota_status(status: TokenQuotaStatus) -> str:
    """Форматирует текущий процент оставшихся токенов и время до сброса квоты для вывода в консоль."""
    minutes, seconds = _remaining_minutes_seconds(status.reset_at)
    percent = round(status.remaining_percent)
    return f"Осталось {percent}% токенов. Сброс через {minutes} мин {seconds} сек."


def _format_quota_exceeded(reset_at: datetime) -> str:
    """Форматирует сообщение об исчерпанной квоте токенов с временем до её сброса."""
    minutes, seconds = _remaining_minutes_seconds(reset_at)
    return f"Лимит токенов исчерпан. Сброс через {minutes} мин {seconds} сек."


def _remaining_minutes_seconds(reset_at: datetime) -> tuple[int, int]:
    """Вычисляет оставшиеся минуты и секунды до момента сброса квоты."""
    remaining = max(reset_at - datetime.now(UTC), timedelta(0))
    total_seconds = int(remaining.total_seconds())
    return total_seconds // 60, total_seconds % 60
