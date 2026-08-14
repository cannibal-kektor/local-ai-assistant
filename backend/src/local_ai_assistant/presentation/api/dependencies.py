from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.application.document_ingestion_service import DocumentIngestionService
from local_ai_assistant.application.generation_registry import GenerationRegistry
from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.domain.user import User
from local_ai_assistant.ports.user_repository import UserRepository

# Ключ, под которым идентификатор пользователя хранится в подписанной сессионной cookie
SESSION_USER_ID_KEY = "user_id"

_AUTH_REQUIRED_MESSAGE = "Необходима авторизация."


def get_chat_service(request: Request) -> ChatService:
    """Возвращает ChatService, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.chat_service


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]


def get_auth_service(request: Request) -> AuthService:
    """Возвращает AuthService, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.auth_service


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_user_repository(request: Request) -> UserRepository:
    """Возвращает UserRepository, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.user_repository


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_token_quota_service(request: Request) -> TokenQuotaService:
    """Возвращает TokenQuotaService, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.token_quota_service


TokenQuotaServiceDep = Annotated[TokenQuotaService, Depends(get_token_quota_service)]


def get_document_ingestion_service(request: Request) -> DocumentIngestionService:
    """Возвращает DocumentIngestionService, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.document_ingestion_service


DocumentIngestionServiceDep = Annotated[DocumentIngestionService, Depends(get_document_ingestion_service)]


def get_document_max_size_bytes(request: Request) -> int:
    """Возвращает настроенный максимальный размер загружаемого документа в байтах."""
    return request.app.state.document_max_size_bytes


DocumentMaxSizeBytesDep = Annotated[int, Depends(get_document_max_size_bytes)]


def get_generation_registry(request: Request) -> GenerationRegistry:
    """Возвращает GenerationRegistry, помещённый в состояние приложения при его создании фабрикой."""
    return request.app.state.generation_registry


GenerationRegistryDep = Annotated[GenerationRegistry, Depends(get_generation_registry)]


def resolve_current_user(request: Request, user_repository: UserRepositoryDep) -> User | None:
    """Определяет текущего пользователя по сессии, не поднимая исключений при её отсутствии."""
    raw_user_id = request.session.get(SESSION_USER_ID_KEY)
    if raw_user_id is None:
        return None
    try:
        user_id = UUID(raw_user_id)
    except ValueError:
        return None
    return user_repository.find_by_id(user_id)


def get_current_user(user: Annotated[User | None, Depends(resolve_current_user)]) -> User:
    """Возвращает авторизованного пользователя или поднимает 401, если сессия недействительна."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_AUTH_REQUIRED_MESSAGE)
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
