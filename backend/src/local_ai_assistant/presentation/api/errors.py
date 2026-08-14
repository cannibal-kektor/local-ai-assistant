from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from local_ai_assistant.application.chat_service import BlankInputError
from local_ai_assistant.application.document_ingestion_service import (
    DocumentTitleTooLongError,
    UnsupportedDocumentTypeError,
)
from local_ai_assistant.application.generation_registry import GenerationNotFoundError
from local_ai_assistant.application.text_document_parser import EmptyDocumentError, InvalidDocumentEncodingError
from local_ai_assistant.application.token_quota_service import TokenLimitExceededError
from local_ai_assistant.application.tool_calling_agent import AgentMaxStepsExceededError
from local_ai_assistant.domain.conversation import ConversationNotFoundError
from local_ai_assistant.ports.document_repository import DocumentRepositoryError, DocumentSaveError
from local_ai_assistant.ports.embedding import EmbeddingError
from local_ai_assistant.ports.llm import LLMError

logger = logging.getLogger(__name__)

_INVALID_REQUEST_MESSAGE = "Некорректный запрос."
_LLM_ERROR_MESSAGE = "Не удалось получить ответ от локальной модели. Попробуйте ещё раз позже."
_AGENT_MAX_STEPS_MESSAGE = "Ассистенту потребовалось слишком много шагов для ответа. Попробуйте переформулировать запрос."
_RETRIEVAL_ERROR_MESSAGE = "Не удалось получить контекст базы знаний. Попробуйте ещё раз позже."
_GENERIC_ERROR_MESSAGE = "Внутренняя ошибка сервера. Попробуйте ещё раз позже."
_NOT_FOUND_MESSAGE = "Ресурс не найден."
_METHOD_NOT_ALLOWED_MESSAGE = "Метод не поддерживается."
_TOKEN_LIMIT_EXCEEDED_MESSAGE = "Лимит токенов исчерпан. Дождитесь сброса лимита."
_UNSUPPORTED_DOCUMENT_TYPE_MESSAGE = "Поддерживаются только текстовые файлы с расширением .txt."
_INVALID_DOCUMENT_ENCODING_MESSAGE = "Файл должен содержать текст в кодировке UTF-8."
_EMPTY_DOCUMENT_MESSAGE = "Файл не должен быть пустым."
_DOCUMENT_TITLE_TOO_LONG_MESSAGE = "Имя файла слишком длинное."
_DOCUMENT_SAVE_ERROR_MESSAGE = "Не удалось сохранить документ."


def register_exception_handlers(app: FastAPI) -> None:
    """Регистрирует обработчики ошибок API"""

    @app.exception_handler(ConversationNotFoundError)
    async def _handle_conversation_not_found(request: Request, exc: ConversationNotFoundError) -> JSONResponse:
        """Возвращает 404, если запрошенный диалог не существует."""
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": _NOT_FOUND_MESSAGE})

    @app.exception_handler(GenerationNotFoundError)
    async def _handle_generation_not_found(request: Request, exc: GenerationNotFoundError) -> JSONResponse:
        """Возвращает 404 для несуществующей или чужой генерации """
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

    @app.exception_handler(AgentMaxStepsExceededError)
    async def _handle_agent_max_steps_exceeded(request: Request, exc: AgentMaxStepsExceededError) -> JSONResponse:
        """Возвращает 502, если агент исчерпал лимит шагов, не сформировав окончательный ответ."""
        logger.error("Агент превысил лимит шагов выполнения: %s", exc)
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": _AGENT_MAX_STEPS_MESSAGE})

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

    @app.exception_handler(UnsupportedDocumentTypeError)
    async def _handle_unsupported_document_type(request: Request, exc: UnsupportedDocumentTypeError) -> JSONResponse:
        """Возвращает 415, если загруженный файл не является текстовым файлом с расширением .txt."""
        return JSONResponse(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            content={"detail": _UNSUPPORTED_DOCUMENT_TYPE_MESSAGE},
        )

    @app.exception_handler(InvalidDocumentEncodingError)
    async def _handle_invalid_document_encoding(
        request: Request, exc: InvalidDocumentEncodingError
    ) -> JSONResponse:
        """Возвращает 400, если содержимое файла не удалось декодировать как UTF-8."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": _INVALID_DOCUMENT_ENCODING_MESSAGE}
        )

    @app.exception_handler(DocumentTitleTooLongError)
    async def _handle_document_title_too_long(request: Request, exc: DocumentTitleTooLongError) -> JSONResponse:
        """Возвращает 400, если имя загруженного файла превышает допустимую длину заголовка документа."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": _DOCUMENT_TITLE_TOO_LONG_MESSAGE}
        )

    @app.exception_handler(EmptyDocumentError)
    async def _handle_empty_document(request: Request, exc: EmptyDocumentError) -> JSONResponse:
        """Возвращает 400, если загруженный файл пуст или содержит только пробельные символы."""
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": _EMPTY_DOCUMENT_MESSAGE})

    @app.exception_handler(DocumentSaveError)
    async def _handle_document_save_error(request: Request, exc: DocumentSaveError) -> JSONResponse:
        """Возвращает 500 при сбое атомарного сохранения документа и его фрагментов в БД."""
        logger.error("Ошибка сохранения документа: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content={"detail": _DOCUMENT_SAVE_ERROR_MESSAGE}
        )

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
