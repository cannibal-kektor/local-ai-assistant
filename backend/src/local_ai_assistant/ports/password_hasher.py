from __future__ import annotations

from typing import Protocol


class PasswordHasher(Protocol):
    def verify(self, password: str, password_hash: str) -> bool:
        """Проверяет соответствие пароля ранее сохранённому хешу."""
        ...
