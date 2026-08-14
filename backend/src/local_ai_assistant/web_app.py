from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from local_ai_assistant.composition import build_app_services
from local_ai_assistant.config import Settings, WebSettings
from local_ai_assistant.presentation.api.app import create_api_app

_WEB_DIR = Path(__file__).resolve().parents[3] / "web"


def create_app() -> FastAPI:
    """Фабрика FastAPI-приложения"""
    settings = Settings.from_env()
    web_settings = WebSettings.from_env()
    services = build_app_services(settings)
    return create_api_app(
        services.chat_service,
        services.auth_service,
        services.user_repository,
        services.token_quota_service,
        services.document_ingestion_service,
        services.generation_registry,
        web_dir=_WEB_DIR,
        session_secret=web_settings.session_secret,
        document_max_size_bytes=settings.document_max_size_bytes,
    )
