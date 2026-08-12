from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.presentation.api.errors import register_exception_handlers
from local_ai_assistant.presentation.api.routes import router

_APP_TITLE = "Локальный ИИ-ассистент API"


def create_api_app(chat_service: ChatService, *, web_dir: Path) -> FastAPI:
    """Создаёт FastAPI-приложение"""
    app = FastAPI(title=_APP_TITLE)
    app.state.chat_service = chat_service

    register_exception_handlers(app)
    app.include_router(router)

    @app.get("/")
    def index() -> FileResponse:
        """Отдаёт главную HTML-страницу браузерного интерфейса."""
        return FileResponse(web_dir / "index.html")

    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    return app
