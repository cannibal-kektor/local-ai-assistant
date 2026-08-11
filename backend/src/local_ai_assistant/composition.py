from __future__ import annotations

from dataclasses import dataclass

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.application.retrieval_service import RetrievalService
from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.composition import (
    create_conversation_repository,
    create_document_repository,
    create_embedding_client,
    create_llm_client,
    create_password_hasher,
    create_token_usage_repository,
    create_user_repository,
)
from local_ai_assistant.ports.user_repository import UserRepository


@dataclass(frozen=True, slots=True)
class AppServices:
    chat_service: ChatService
    auth_service: AuthService
    user_repository: UserRepository
    token_quota_service: TokenQuotaService


def build_app_services(settings: Settings) -> AppServices:
    """Собирает сервисы приложения из настроек и реализаций инфраструктуры."""
    conversation_repository = create_conversation_repository(settings)
    user_repository = create_user_repository(settings)
    token_usage_repository = create_token_usage_repository(settings)
    llm_client = create_llm_client(settings)
    embedding_client = create_embedding_client(settings)
    document_repository = create_document_repository(settings)
    password_hasher = create_password_hasher()

    token_quota_service = TokenQuotaService(repository=token_usage_repository, limit=settings.token_limit_per_hour)
    retrieval_service = RetrievalService(
        embedding_client=embedding_client,
        document_repository=document_repository,
        top_k=settings.rag_top_k,
        min_similarity=settings.rag_min_similarity,
    )
    chat_service = ChatService(
        llm_client=llm_client,
        conversation_repository=conversation_repository,
        token_quota_service=token_quota_service,
        retrieval_service=retrieval_service,
    )
    auth_service = AuthService(user_repository=user_repository, password_hasher=password_hasher)

    return AppServices(
        chat_service=chat_service,
        auth_service=auth_service,
        user_repository=user_repository,
        token_quota_service=token_quota_service,
    )
