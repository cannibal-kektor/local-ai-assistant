from __future__ import annotations

from local_ai_assistant.domain.user import User
from local_ai_assistant.ports.password_hasher import PasswordHasher
from local_ai_assistant.ports.user_repository import UserRepository


class AuthService:
    def __init__(self, user_repository: UserRepository, password_hasher: PasswordHasher) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher

    def authenticate(self, username: str, password: str) -> User | None:
        """Проверяет имя пользователя и пароль и возвращает пользователя при успешной аутентификации."""
        user = self._user_repository.find_by_username(username)
        if user is None:
            return None
        if not self._password_hasher.verify(password, user.password_hash):
            return None
        return user
