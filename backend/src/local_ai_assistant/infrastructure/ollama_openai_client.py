from __future__ import annotations

from collections.abc import Sequence

import openai
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMError


class OllamaOpenAIClient:
    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self._client = OpenAI(base_url=base_url, api_key=api_key)
        self._model = model

    def generate(self, messages: Sequence[Message]) -> str:
        payload: list[ChatCompletionMessageParam] = [
            {"role": message.role, "content": message.content} for message in messages
        ]
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=payload,
            )
        except openai.APIError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc

        if not response.choices:
            raise LLMError("Ollama returned no response choices")

        content = response.choices[0].message.content
        if not content or not content.strip():
            raise LLMError("Ollama returned an empty response")
        return content
