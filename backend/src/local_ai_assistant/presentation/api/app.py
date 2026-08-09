from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from local_ai_assistant.application.auth_service import AuthService
from local_ai_assistant.application.chat_service import ChatService
from local_ai_assistant.domain.user import User
from local_ai_assistant.ports.user_repository import UserRepository
from local_ai_assistant.presentation.api.auth_routes import router as auth_router
from local_ai_assistant.presentation.api.dependencies import resolve_current_user
from local_ai_assistant.presentation.api.errors import register_exception_handlers
from local_ai_assistant.presentation.api.routes import router

_APP_TITLE = "Локальный ИИ-ассистент API"


def create_api_app(
    chat_service: ChatService,
    auth_service: AuthService,
    user_repository: UserRepository,
    *,
    web_dir: Path,
    session_secret: str,
) -> FastAPI:
    """Создаёт FastAPI-приложение"""
    app = FastAPI(title=_APP_TITLE)
    app.state.chat_service = chat_service
    app.state.auth_service = auth_service
    app.state.user_repository = user_repository

    app.add_middleware(SessionMiddleware, secret_key=session_secret)

    register_exception_handlers(app)
    app.include_router(auth_router)
    app.include_router(router)

    @app.get("/", response_model=None)
    def index(user: Annotated[User | None, Depends(resolve_current_user)]) -> FileResponse | RedirectResponse:
        """Отдаёт страницу чата авторизованному пользователю или перенаправляет на страницу входа."""
        if user is None:
            return RedirectResponse(url="/login")
        return FileResponse(web_dir / "index.html")

    @app.get("/login")
    def login_page() -> FileResponse:
        return FileResponse(web_dir / "login.html")

    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    return app
