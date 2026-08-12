from __future__ import annotations

import uuid

import psycopg
from psycopg.rows import dict_row

from local_ai_assistant.domain.user import User

_SELECT_USER_BY_USERNAME = """
SELECT id, username, password_hash, created_at
FROM users
WHERE username = %s
"""

_SELECT_USER_BY_ID = """
SELECT id, username, password_hash, created_at
FROM users
WHERE id = %s
"""

_ID = "id"
_USERNAME = "username"
_PASSWORD_HASH = "password_hash"
_CREATED_AT = "created_at"


class PsycopgUserRepository:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def find_by_username(self, username: str) -> User | None:
        """Возвращает пользователя по имени или None, если он не найден."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_SELECT_USER_BY_USERNAME, (username,)).fetchone()
        return _to_user(row)

    def find_by_id(self, user_id: uuid.UUID) -> User | None:
        """Возвращает пользователя по идентификатору или None, если он не найден."""
        with psycopg.connect(self._database_url, row_factory=dict_row) as connection:
            row = connection.execute(_SELECT_USER_BY_ID, (user_id,)).fetchone()
        return _to_user(row)


def _to_user(row: dict | None) -> User | None:
    """Преобразует строку результата запроса в доменный объект User."""
    if row is None:
        return None
    return User(
        id=row[_ID],
        username=row[_USERNAME],
        password_hash=row[_PASSWORD_HASH],
        created_at=row[_CREATED_AT],
    )
