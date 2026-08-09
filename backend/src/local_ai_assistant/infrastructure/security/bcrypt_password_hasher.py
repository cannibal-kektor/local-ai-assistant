from __future__ import annotations

import bcrypt


class BcryptPasswordHasher:
    def verify(self, password: str, password_hash: str) -> bool:
        """Проверяет соответствие пароля сохранённому bcrypt-хешу."""
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:
            return False
