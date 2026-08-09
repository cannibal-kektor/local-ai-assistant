from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from local_ai_assistant.composition import build_chat_service
from local_ai_assistant.config import Settings
from local_ai_assistant.presentation.api.app import create_api_app

_WEB_DIR = Path(__file__).resolve().parents[3] / "web"


def create_app() -> FastAPI:
    """Фабрика FastAPI-приложения"""
    settings = Settings.from_env()
    chat_service = build_chat_service(settings)
    return create_api_app(chat_service, web_dir=_WEB_DIR)
