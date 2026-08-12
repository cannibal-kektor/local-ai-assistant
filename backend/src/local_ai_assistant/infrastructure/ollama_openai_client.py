from __future__ import annotations

from collections.abc import Sequence

import openai
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMError


# Ollama предоставляет HTTP API, совместимый с OpenAI, поэтому
# используем стандартный OpenAI SDK
class OllamaOpenAIClient:
    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        """Создаёт клиента, обращающегося к Ollama через OpenAI-совместимый API."""
        self._client = OpenAI(base_url=base_url, api_key=api_key)
        self._model = model

    def generate(self, messages: Sequence[Message]) -> str:
        """Отправляет сообщения локальной модели и возвращает сгенерированный ответ."""
        # Преобразуем доменные сообщения в формат запроса OpenAI-совместимого API
        payload: list[ChatCompletionMessageParam] = [
            {"role": message.role, "content": message.content} for message in messages
        ]
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=payload,
            )
        except openai.APIError as exc:
            raise LLMError(f"Запрос к Ollama завершился ошибкой: {exc}") from exc

        if not response.choices:
            raise LLMError("Ollama не вернула ни одного варианта ответа")

        content = response.choices[0].message.content
        if not content or not content.strip():
            raise LLMError("Ollama вернула пустой ответ")
        return content
