from __future__ import annotations

import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from llama_cpp import Llama

from local_ai_assistant.domain.message import Message
from local_ai_assistant.ports.llm import LLMError

logger = logging.getLogger(__name__)


class ModelLoadError(LLMError):
    pass


class GenerationError(LLMError):
    pass


class LlamaCppClient:
    def __init__(
        self,
        model_path: Path,
        context_size: int,
        threads: int,
        max_tokens: int,
        temperature: float,
        top_p: float,
        verbose: bool,
    ) -> None:
        try:
            self._llm = Llama(
                model_path=str(model_path),
                n_ctx=context_size,
                n_threads=threads,
                n_gpu_layers=0,
                verbose=verbose,
            )
        except Exception as exc:
            raise ModelLoadError(f"failed to load model from {model_path}: {exc}") from exc
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._top_p = top_p
        logger.info("Loaded model from %s", model_path)

    def generate(self, messages: Sequence[Message]) -> str:
        request_messages = [
            {"role": message.role, "content": message.content} for message in messages
        ]
        try:
            response = self._llm.create_chat_completion(
                messages=request_messages,  # type: ignore[arg-type]
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                top_p=self._top_p,
            )
        except Exception as exc:
            raise GenerationError(f"model generation failed: {exc}") from exc
        return self._extract_content(response)

    @staticmethod
    def _extract_content(response: Any) -> str:
        try:
            content = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GenerationError("unexpected response structure from the model") from exc
        if not isinstance(content, str):
            raise GenerationError("model response content was not text")
        stripped = content.strip()
        if not stripped:
            raise GenerationError("model returned an empty response")
        return stripped
