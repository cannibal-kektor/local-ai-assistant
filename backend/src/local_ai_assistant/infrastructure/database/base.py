from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


# Общий базовый класс ORM-моделей, объединяющий их метаданные для создания таблиц
class Base(DeclarativeBase):
    pass
