from __future__ import annotations

import json
from collections.abc import Iterator, Sequence

import openai
from openai import OpenAI
from openai.types import CompletionUsage
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionFunctionToolParam,
    ChatCompletionMessage,
    ChatCompletionMessageFunctionToolCallParam,
    ChatCompletionMessageParam,
    ChatCompletionMessageToolCallUnion,
    ChatCompletionSystemMessageParam,
    ChatCompletionToolMessageParam,
    ChatCompletionUserMessageParam,
)

from local_ai_assistant.ports.llm import (
    AgentMessage,
    CancellationCheck,
    LLMError,
    LLMResponse,
    LLMStreamCompleted,
    LLMStreamEvent,
    LLMTextDelta,
)
from local_ai_assistant.ports.tool import ToolCall, ToolDefinition


# Ollama предоставляет HTTP API, совместимый с OpenAI, поэтому
# используем стандартный OpenAI SDK
class OllamaOpenAIClient:
    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        """Создаёт клиента, обращающегося к Ollama через OpenAI-совместимый API."""
        self._client = OpenAI(base_url=base_url, api_key=api_key)
        self._model = model

    def generate(self, messages: Sequence[AgentMessage], tools: Sequence[ToolDefinition]) -> LLMResponse:
        """Отправляет сообщения и доступные инструменты локальной модели и возвращает ответ вместе
        с фактическим использованием токенов. Ответ может содержать текст и/или вызовы инструментов."""
        payload: list[ChatCompletionMessageParam] = [_to_api_message(message) for message in messages]
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=payload,
                tools=[_to_api_tool_definition(tool) for tool in tools] if tools else openai.NOT_GIVEN,
            )
        except openai.OpenAIError as exc:
            raise LLMError(f"Запрос к Ollama завершился ошибкой: {exc}") from exc

        if not response.choices:
            raise LLMError("Ollama не вернула ни одного варианта ответа")

        return _to_llm_response(response.choices[0].message, response.usage)

    def generate_stream(
        self,
        messages: Sequence[AgentMessage],
        tools: Sequence[ToolDefinition],
        cancellation_check: CancellationCheck,
    ) -> Iterator[LLMStreamEvent]:
        """Потоково получает ответ модели, проверяет отмену на каждом чанке провайдера и отдаёт
        текстовые фрагменты по мере поступления с итоговым LLMResponse по завершении."""
        payload: list[ChatCompletionMessageParam] = [_to_api_message(message) for message in messages]
        saw_any_chunk = False
        try:
            with self._client.chat.completions.stream(
                model=self._model,
                messages=payload,
                tools=[_to_api_tool_definition(tool) for tool in tools] if tools else openai.NOT_GIVEN,
                stream_options={"include_usage": True},
            ) as stream:
                for event in stream:
                    if event.type == "chunk":
                        saw_any_chunk = True
                        cancellation_check()
                    elif event.type == "content.delta" and event.delta:
                        yield LLMTextDelta(text=event.delta)
                if not saw_any_chunk:
                    raise LLMError("Ollama не вернула ни одного варианта ответа")
                completion = stream.get_final_completion()

        except openai.OpenAIError as exc:
            raise LLMError(f"Запрос к Ollama завершился ошибкой во время потоковой передачи: {exc}") from exc

        if not completion.choices:
            raise LLMError("Ollama не вернула ни одного варианта ответа")

        yield LLMStreamCompleted(response=_to_llm_response(completion.choices[0].message, completion.usage))


def _to_llm_response(message: ChatCompletionMessage, usage: CompletionUsage | None) -> LLMResponse:
    """Преобразует итоговое сообщение модели и использование токенов в проектный LLMResponse."""
    tool_calls = _parse_tool_calls(message.tool_calls)
    content = message.content
    if not tool_calls and (content is None or not content.strip()):
        raise LLMError("Ollama вернула пустой ответ")

    if usage is None:
        raise LLMError("Ollama не вернула данные об использовании токенов")

    prompt_tokens = usage.prompt_tokens
    completion_tokens = usage.completion_tokens
    if prompt_tokens is None or completion_tokens is None or prompt_tokens < 0 or completion_tokens < 0:
        raise LLMError("Ollama вернула некорректные данные об использовании токенов")

    return LLMResponse(
        content=content,
        tool_calls=tool_calls,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )


def _to_api_message(message: AgentMessage) -> ChatCompletionMessageParam:
    """Преобразует транзитное сообщение агента в формат запроса OpenAI-совместимого API."""
    content = message.content or ""

    match message.role:
        case "tool":
            return ChatCompletionToolMessageParam(role="tool", tool_call_id=message.tool_call_id or "", content=content)
        case "assistant" if message.tool_calls:
            return ChatCompletionAssistantMessageParam(
                role="assistant",
                content=message.content,
                tool_calls=[_to_api_tool_call(tc) for tc in message.tool_calls],
            )
        case "assistant":
            return ChatCompletionAssistantMessageParam(role="assistant", content=content)
        case "system":
            return ChatCompletionSystemMessageParam(role="system", content=content)
        case _:
            return ChatCompletionUserMessageParam(role="user", content=content)


def _to_api_tool_call(tool_call: ToolCall) -> ChatCompletionMessageFunctionToolCallParam:
    """Преобразует вызов инструмента обратно в формат OpenAI-совместимого API для повторной
    отправки в истории транзитного диалога."""
    return ChatCompletionMessageFunctionToolCallParam(
        id=tool_call.id,
        type="function",
        function={"name": tool_call.name, "arguments": json.dumps(dict(tool_call.arguments), ensure_ascii=False)},
    )


def _to_api_tool_definition(tool: ToolDefinition) -> ChatCompletionFunctionToolParam:
    """Преобразует проектное описание инструмента в формат function tool OpenAI-совместимого API."""
    return ChatCompletionFunctionToolParam(
        type="function",
        function={"name": tool.name, "description": tool.description, "parameters": dict(tool.parameters)},
    )


def _parse_tool_calls(raw_tool_calls: Sequence[ChatCompletionMessageToolCallUnion] | None) -> tuple[ToolCall, ...]:
    """Разбирает вызовы инструментов, возвращённые моделью, включая аргументы в формате JSON.
    Модель не всегда генерирует корректный JSON — в этом случае аргументы считаются пустыми,
    а дальнейшую проверку выполняет сам инструмент."""
    if not raw_tool_calls:
        return ()
    parsed: list[ToolCall] = []
    for raw in raw_tool_calls:
        if raw.type != "function":
            continue
        try:
            arguments = json.loads(raw.function.arguments)
        except json.JSONDecodeError:
            arguments = {}
        if not isinstance(arguments, dict):
            arguments = {}
        parsed.append(ToolCall(id=raw.id, name=raw.function.name, arguments=arguments))
    return tuple(parsed)
