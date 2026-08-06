from __future__ import annotations

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMClient


class BlankInputError(ValueError):
    pass


class ChatService:
    def __init__(self, llm_client: LLMClient) -> None:
        """Сохраняет клиента LLM, используемого для получения ответов."""
        self._llm_client = llm_client

    def send(self, user_text: str) -> str:
        """Отправляет текст пользователя языковой модели и возвращает её ответ."""
        text = user_text.strip()
        if not text:
            raise BlankInputError("текст сообщения пользователя не должен быть пустым")
        messages = (Message(role="user", content=text),)
        return self._llm_client.generate(messages)
