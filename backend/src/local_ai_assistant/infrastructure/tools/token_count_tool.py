from __future__ import annotations

import json
from collections.abc import Mapping

from tokenizers import Tokenizer

from local_ai_assistant.ports.tool import ToolDefinition, ToolResult

_DEFINITION = ToolDefinition(
    name="TokenCount",
    description=(
        "Подсчитывает количество токенов в переданном тексте. Учитывает "
        "только сам переданный текст — не системные инструкции, не контекст базы знаний, не "
        "историю диалога и не токены ответа модели."
    ),
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Текст, для которого нужно посчитать токены"},
        },
        "required": ["text"],
    },
)


class TokenCountTool:
    def __init__(self, tokenizer_model: str) -> None:
        """Загружает настроенный токенизатор один раз при создании инструмента."""
        self._tokenizer = Tokenizer.from_pretrained(tokenizer_model)
        self._tokenizer_model = tokenizer_model

    @property
    def definition(self) -> ToolDefinition:
        return _DEFINITION

    def execute(self, arguments: Mapping[str, object]) -> ToolResult:
        """Подсчитывает количество токенов переданного текста с помощью загруженного токенизатора.
        add_special_tokens=False гарантирует, что считаются только токены самого текста, без
        автоматически добавляемых служебных токенов"""
        text = arguments.get("text")
        if not isinstance(text, str):
            return _error_result("параметр text должен быть строкой")

        token_count = len(self._tokenizer.encode(text, add_special_tokens=False).ids)
        payload = {"tokens": token_count, "tokenizer": self._tokenizer_model}
        return ToolResult(ok=True, content=json.dumps(payload, ensure_ascii=False))


def _error_result(message: str) -> ToolResult:
    return ToolResult(ok=False, content=json.dumps({"ok": False, "error": message}, ensure_ascii=False))
