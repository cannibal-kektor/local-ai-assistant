from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from local_ai_assistant.application.chat_service import BlankInputError
from local_ai_assistant.application.token_quota_service import TokenLimitExceededError
from local_ai_assistant.domain.conversation import ConversationNotFoundError
from local_ai_assistant.ports.document_repository import DocumentRepositoryError
from local_ai_assistant.ports.embedding import EmbeddingError
from local_ai_assistant.ports.llm import LLMError

logger = logging.getLogger(__name__)

_INVALID_REQUEST_MESSAGE = "Некорректный запрос."
_LLM_ERROR_MESSAGE = "Не удалось получить ответ от локальной модели. Попробуйте ещё раз позже."
_RETRIEVAL_ERROR_MESSAGE = "Не удалось получить контекст базы знаний. Попробуйте ещё раз позже."
_GENERIC_ERROR_MESSAGE = "Внутренняя ошибка сервера. Попробуйте ещё раз позже."
_NOT_FOUND_MESSAGE = "Ресурс не найден."
_METHOD_NOT_ALLOWED_MESSAGE = "Метод не поддерживается."
_TOKEN_LIMIT_EXCEEDED_MESSAGE = "Лимит токенов исчерпан. Дождитесь сброса лимита."


def register_exception_handlers(app: FastAPI) -> None:
    """Регистрирует обработчики ошибок API"""

    @app.exception_handler(ConversationNotFoundError)
    async def _handle_conversation_not_found(request: Request, exc: ConversationNotFoundError) -> JSONResponse:
        """Возвращает 404, если запрошенный диалог не существует."""
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": _NOT_FOUND_MESSAGE})

    @app.exception_handler(BlankInputError)
    async def _handle_blank_input(request: Request, exc: BlankInputError) -> JSONResponse:
        """Возвращает 400, если сообщение пользователя оказалось пустым."""
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": _INVALID_REQUEST_MESSAGE})

    @app.exception_handler(TokenLimitExceededError)
    async def _handle_token_limit_exceeded(request: Request, exc: TokenLimitExceededError) -> JSONResponse:
        """Возвращает 429, если пользователь исчерпал часовую квоту токенов."""
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": _TOKEN_LIMIT_EXCEEDED_MESSAGE},
        )

    @app.exception_handler(LLMError)
    async def _handle_llm_error(request: Request, exc: LLMError) -> JSONResponse:
        """Возвращает 502 при сбое обращения к локальной модели, не раскрывая детали ошибки клиенту."""
        logger.error("Ошибка обращения к языковой модели: %s", exc)
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": _LLM_ERROR_MESSAGE})

    @app.exception_handler(EmbeddingError)
    async def _handle_embedding_error(request: Request, exc: EmbeddingError) -> JSONResponse:
        """Возвращает 502 при сбое получения эмбеддинга, не раскрывая детали ошибки клиенту."""
        logger.error("Ошибка получения эмбеддинга: %s", exc)
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": _RETRIEVAL_ERROR_MESSAGE})

    @app.exception_handler(DocumentRepositoryError)
    async def _handle_document_repository_error(request: Request, exc: DocumentRepositoryError) -> JSONResponse:
        """Возвращает 502 при сбое поиска по базе знаний, не раскрывая детали ошибки клиенту."""
        logger.error("Ошибка поиска похожих фрагментов документов: %s", exc)
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": _RETRIEVAL_ERROR_MESSAGE})

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Возвращает 400 при некорректном теле запроса или параметрах пути."""
        logger.info("Некорректный запрос %s: %s", request.url, exc)
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": _INVALID_REQUEST_MESSAGE})

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        """Логирует непредвиденную ошибку сервера и возвращает клиенту общее сообщение."""
        logger.exception("Необработанная ошибка при обработке запроса %s", request.url)
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            content={"detail": _GENERIC_ERROR_MESSAGE})
