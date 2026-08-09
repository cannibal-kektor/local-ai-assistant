from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from local_ai_assistant.presentation.api.dependencies import SESSION_USER_ID_KEY, AuthServiceDep
from local_ai_assistant.presentation.api.schemas import LoginRequest, LoginResponse, LogoutResponse

router = APIRouter(prefix="/api/auth")

_INVALID_CREDENTIALS_MESSAGE = "Неверное имя пользователя или пароль."
_LOGOUT_MESSAGE = "Вы вышли из системы."


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, auth_service: AuthServiceDep) -> LoginResponse:
    """Проверяет имя пользователя и пароль и создаёт сессию при успешной аутентификации."""
    user = auth_service.authenticate(payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_INVALID_CREDENTIALS_MESSAGE)
    request.session[SESSION_USER_ID_KEY] = str(user.id)
    return LoginResponse(username=user.username)


@router.post("/logout", response_model=LogoutResponse)
def logout(request: Request) -> LogoutResponse:
    """Очищает сессию пользователя."""
    request.session.clear()
    return LogoutResponse(detail=_LOGOUT_MESSAGE)
