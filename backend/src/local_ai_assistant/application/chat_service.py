from __future__ import annotations

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMClient


class BlankInputError(ValueError):
    pass


class ChatService:
    def __init__(self, llm_client: LLMClient, system_prompt: str) -> None:
        self._llm_client = llm_client
        self._system_prompt = system_prompt

    def send(self, user_text: str) -> str:
        text = user_text.strip()
        if not text:
            raise BlankInputError("user input must not be blank")
        messages = (
            Message(role="system", content=self._system_prompt),
            Message(role="user", content=text),
        )
        return self._llm_client.generate(messages)
