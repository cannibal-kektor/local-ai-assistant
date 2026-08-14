from __future__ import annotations

from dataclasses import dataclass

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.application.document_ingestion_service import DocumentIngestionService
from local_ai_assistant.application.generation_registry import GenerationRegistry
from local_ai_assistant.application.retrieval_service import RetrievalService
from local_ai_assistant.application.token_quota_service import TokenQuotaService
from local_ai_assistant.application.tool_calling_agent import ToolCallingAgent
from local_ai_assistant.config import Settings
from local_ai_assistant.infrastructure.composition import (
    create_conversation_repository,
    create_document_repository,
    create_embedding_client,
    create_llm_client,
    create_password_hasher,
    create_token_usage_repository,
    create_tools,
    create_user_repository,
)
from local_ai_assistant.ports.user_repository import UserRepository


@dataclass(frozen=True, slots=True)
class AppServices:
    chat_service: ChatService
    auth_service: AuthService
    user_repository: UserRepository
    token_quota_service: TokenQuotaService
    document_ingestion_service: DocumentIngestionService
    generation_registry: GenerationRegistry


def build_app_services(settings: Settings) -> AppServices:
    """Собирает сервисы приложения из настроек и реализаций инфраструктуры."""
    conversation_repository = create_conversation_repository(settings)
    user_repository = create_user_repository(settings)
    token_usage_repository = create_token_usage_repository(settings)
    llm_client = create_llm_client(settings)
    embedding_client = create_embedding_client(settings)
    document_repository = create_document_repository(settings)
    password_hasher = create_password_hasher()
    tools = create_tools(settings)

    token_quota_service = TokenQuotaService(repository=token_usage_repository, limit=settings.token_limit_per_hour)
    retrieval_service = RetrievalService(
        embedding_client=embedding_client,
        document_repository=document_repository,
        top_k=settings.rag_top_k,
        min_similarity=settings.rag_min_similarity,
    )
    tool_calling_agent = ToolCallingAgent(llm_client=llm_client, tools=tools, max_steps=settings.agent_max_steps)
    generation_registry = GenerationRegistry()
    chat_service = ChatService(
        tool_calling_agent=tool_calling_agent,
        conversation_repository=conversation_repository,
        token_quota_service=token_quota_service,
        retrieval_service=retrieval_service,
        generation_registry=generation_registry,
    )
    auth_service = AuthService(user_repository=user_repository, password_hasher=password_hasher)

    document_ingestion_service = DocumentIngestionService(
        embedding_client=embedding_client,
        document_repository=document_repository,
        chunk_size=settings.document_chunk_size,
        chunk_overlap=settings.document_chunk_overlap,
    )

    return AppServices(
        chat_service=chat_service,
        auth_service=auth_service,
        user_repository=user_repository,
        token_quota_service=token_quota_service,
        document_ingestion_service=document_ingestion_service,
        generation_registry=generation_registry,
    )
