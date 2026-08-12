from __future__ import annotations

from collections.abc import Sequence

import openai
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMError, LLMResponse


# Ollama предоставляет HTTP API, совместимый с OpenAI, поэтому
# используем стандартный OpenAI SDK
class OllamaOpenAIClient:
    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        """Создаёт клиента, обращающегося к Ollama через OpenAI-совместимый API."""
        self._client = OpenAI(base_url=base_url, api_key=api_key)
        self._model = model

    def generate(self, messages: Sequence[Message]) -> LLMResponse:
        """Отправляет сообщения локальной модели и возвращает ответ вместе с фактическим использованием токенов."""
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

        usage = response.usage
        if usage is None:
            raise LLMError("Ollama не вернула данные об использовании токенов")
        prompt_tokens = usage.prompt_tokens
        completion_tokens = usage.completion_tokens
        if prompt_tokens is None or completion_tokens is None or prompt_tokens < 0 or completion_tokens < 0:
            raise LLMError("Ollama вернула некорректные данные об использовании токенов")

        return LLMResponse(content=content, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)
