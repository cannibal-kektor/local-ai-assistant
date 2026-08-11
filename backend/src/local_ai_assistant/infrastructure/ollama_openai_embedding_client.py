from __future__ import annotations

from collections.abc import Sequence

import openai
from openai import OpenAI

from local_ai_assistant.ports.embedding import EmbeddingError


# Ollama предоставляет HTTP API для эмбеддингов, совместимый с OpenAI, поэтому
# используем стандартный OpenAI SDK, как и для генерации ответов
class OllamaOpenAIEmbeddingClient:
    def __init__(self, base_url: str, api_key: str, model: str, embedding_dimension: int) -> None:
        """Создаёт клиента эмбеддингов, обращающегося к Ollama через OpenAI-совместимый API.
        embedding_dimension — ожидаемая размерность вектора для выбранной модели эмбеддингов,
        задаётся конфигурацией, так как она также зафиксирована в схеме PostgreSQL."""
        self._client = OpenAI(base_url=base_url, api_key=api_key)
        self._model = model
        self._embedding_dimension = embedding_dimension

    def embed(self, text: str) -> Sequence[float]:
        """Отправляет текст модели эмбеддингов и возвращает вектор, проверив его размерность."""
        try:
            response = self._client.embeddings.create(model=self._model, input=text)
        except openai.APIError as exc:
            raise EmbeddingError(f"Запрос эмбеддинга к Ollama завершился ошибкой: {exc}") from exc

        if not response.data:
            raise EmbeddingError("Ollama не вернула ни одного эмбеддинга")

        embedding = response.data[0].embedding
        if not embedding or len(embedding) != self._embedding_dimension:
            actual = len(embedding) if embedding else 0
            raise EmbeddingError(
                f"Ollama вернула эмбеддинг неожиданной размерности: {actual}, ожидалось {self._embedding_dimension}"
            )
        if all(value == 0.0 for value in embedding):
            raise EmbeddingError("Ollama вернула нулевой эмбеддинг")

        return embedding
